proc find_files {dir pattern} {
    set found [glob -nocomplain -directory $dir -types f $pattern]
    foreach sub [glob -nocomplain -directory $dir -types d *] {
        lappend found {*}[find_files $sub $pattern]
    }
    return $found
}

proc env_or {name default} {
    if {[info exists ::env($name)] && $::env($name) ne ""} {
        return $::env($name)
    }
    return $default
}

if {[info exists ::env(STACK_MB)] && ![info exists ::env(BUILD_INNER)]} {
    set ::env(BUILD_INNER) 1
    set vivado [lindex [glob /home/user/Xilinx/Vivado/*/bin/vivado] end]
    if {[catch {
        exec $vivado -stack $::env(STACK_MB) -mode batch -source [info script] \
            -log $::env(OUT_DIR)/vivado_inner.log -journal $::env(OUT_DIR)/vivado_inner.jou -notrace \
            >@ stdout 2>@ stderr
    } message]} {
        puts "Error: $message"
        exit 1
    }
    exit 0
}

set top $::env(TOP)
set part $::env(PART)
set srcs $::env(SRCS_DIR)
set out $::env(OUT_DIR)
set period [env_or CLOCK_PERIOD 10.0]
set clock [env_or CLOCK_PORT CLK_SYS]
set mode [env_or MODE ooc]
set threads [env_or NUM_JOBS 4]
set stop [env_or STOP ""]
set net_cell [env_or NET_CELL ""]

# Utilization of the network instance only (board design: network inside the test environment)
proc report_net {file} {
    global net_cell
    if {$net_cell eq ""} {
        return
    }
    set cells [get_cells -hierarchical -filter "NAME =~ *$net_cell || NAME == $net_cell"]
    if {[llength $cells] > 0} {
        report_utilization -cells [lindex $cells 0] -file $file
    }
}

if {[catch {
    set_param general.maxThreads $threads

    foreach mem [find_files $srcs *.mem] {
        file copy -force $mem .
    }
    set verilog [find_files $srcs *.v]
    set systemverilog [find_files $srcs *.sv]
    set vhdl [find_files $srcs *.vhd]
    if {$verilog ne ""} {read_verilog $verilog}
    if {$systemverilog ne ""} {read_verilog -sv $systemverilog}
    if {$vhdl ne ""} {read_vhdl $vhdl}
    foreach xdc [find_files $srcs *.xdc] {
        read_xdc $xdc
    }

    if {$mode eq "ooc"} {
        synth_design -top $top -part $part -mode out_of_context
        create_clock -name $clock -period $period [get_ports $clock]
    } else {
        synth_design -top $top -part $part
    }
    write_checkpoint -force $out/${top}_synth.dcp
    report_utilization -file $out/utilization_synth.rpt
    report_timing_summary -file $out/timing_synth.rpt
    report_net $out/utilization_net_synth.rpt

    if {$stop eq "synth"} {
        exit 0
    }

    opt_design
    place_design
    route_design
    write_checkpoint -force $out/${top}_routed.dcp
    report_utilization -file $out/utilization_impl.rpt
    report_utilization -hierarchical -file $out/utilization_hierarchical.rpt
    report_net $out/utilization_net_impl.rpt
    report_timing_summary -max_paths 10 -file $out/timing_impl.rpt
    report_power -file $out/power.rpt
    report_drc -file $out/drc.rpt
    report_clock_utilization -file $out/clock_utilization.rpt

    if {$mode ne "ooc"} {
        write_bitstream -force $out/$top.bit
    }
} message]} {
    puts "Error: $message"
    exit 1
}
exit 0
