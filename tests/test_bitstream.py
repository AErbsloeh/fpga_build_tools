import pytest

from fpga_build_tools.bitstream import (
    BitstreamReader,
    BitstreamVendor,
    write_bitstream_into_cheader,
    write_into_bitstream_file,
    write_into_bitstream_text,
)

PAYLOAD = (
    b"\xff" * 32
    + b"\x00\x00\x00\xbb\x11\x22\x00\x44"
    + b"\xaa\x99\x55\x66"
    + bytes(range(64))
)


def _write(tmp_path, name: str, content: bytes):
    path = tmp_path / name
    path.write_bytes(content)
    return path


def test_amd_bit_file_header_is_removed(tmp_path):
    header = b"\x00\x09\x0f\xf0\x0f\xf0\x0f\xf0\x0f\xf0\x00\x01a\x00\x0adesign;UTF\x00e\x00\x00\x00\x60"
    path = _write(tmp_path, "design.bit", header + PAYLOAD)

    assert BitstreamReader.read(BitstreamVendor.AMD, path) == PAYLOAD
    assert (
        BitstreamReader.read(BitstreamVendor.AMD, path, remove_header=False)
        == header + PAYLOAD
    )


def test_amd_bin_file_stays_unchanged(tmp_path):
    path = _write(tmp_path, "design.bin", PAYLOAD)

    assert BitstreamReader.read(BitstreamVendor.AMD, str(path)) == PAYLOAD


def test_amd_rejects_files_without_padding_or_sync_word(tmp_path):
    with pytest.raises(ValueError, match="padding"):
        BitstreamReader.read(
            BitstreamVendor.AMD, _write(tmp_path, "a.bit", b"\x01" * 100)
        )
    with pytest.raises(ValueError, match="Sync word"):
        BitstreamReader.read(
            BitstreamVendor.AMD, _write(tmp_path, "b.bit", b"\xff" * 32 + b"\x01" * 100)
        )


def test_lattice_accepts_only_bin_files(tmp_path):
    assert (
        BitstreamReader.read(
            BitstreamVendor.LATTICE, _write(tmp_path, "design.bin", b"\x7e\xaa\x99\x7e")
        )
        == b"\x7e\xaa\x99\x7e"
    )
    with pytest.raises(ValueError, match="extension"):
        BitstreamReader.read(
            BitstreamVendor.LATTICE, _write(tmp_path, "design.bit", b"\x7e\xaa\x99\x7e")
        )


def test_cologne_chip_accepts_binary_bit_file_but_not_the_ascii_cfg(tmp_path):
    content = bytes([0xD9, 0x01, 0xED, 0x00])

    assert (
        BitstreamReader.read(
            BitstreamVendor.CCGM, _write(tmp_path, "blink_00.cfg.bit", content)
        )
        == content
    )
    with pytest.raises(ValueError, match="ASCII"):
        BitstreamReader.read(
            BitstreamVendor.CCGM, _write(tmp_path, "blink_00.cfg", b"D9 01 ED 00\n")
        )


def test_empty_files_are_rejected(tmp_path):
    with pytest.raises(ValueError, match="empty"):
        BitstreamReader.read(
            BitstreamVendor.LATTICE, _write(tmp_path, "design.bin", b"")
        )


@pytest.mark.parametrize("vendor", ["amd", "AMD", "lattice", BitstreamVendor.LATTICE])
def test_read_accepts_enum_and_name_of_the_vendor(tmp_path, vendor):
    path = _write(tmp_path, "design.bin", PAYLOAD)

    assert BitstreamReader.read(vendor, path) == PAYLOAD


def test_read_rejects_an_unknown_vendor(tmp_path):
    with pytest.raises(ValueError, match="vendor"):
        BitstreamReader.read("xilinx", _write(tmp_path, "design.bin", PAYLOAD))


def test_write_binary_file(tmp_path):
    write_into_bitstream_file(tmp_path / "a.bin", PAYLOAD)

    assert (tmp_path / "a.bin").read_bytes() == PAYLOAD
    with pytest.raises(ValueError, match="binary"):
        write_into_bitstream_file(tmp_path / "a.txt", PAYLOAD)


def test_write_text_file(tmp_path):
    write_into_bitstream_text(tmp_path / "a.bin", bytes(range(20)))

    lines = (tmp_path / "a.txt").read_text().splitlines()
    assert lines[1] == "00000001  10 11 12 13"


def test_write_c_header(tmp_path):
    write_bitstream_into_cheader(tmp_path / "a.h", bytes(range(16)))

    content = (tmp_path / "a.h").read_text()
    assert "const uint8_t bitstream[16] = {" in content
    assert "0x08, 0x09, 0x0A, 0x0B, 0x0C, 0x0D, 0x0E, 0x0F," in content
