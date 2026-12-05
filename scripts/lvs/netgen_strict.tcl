# netgen setup for tt_um_chua_analog_gf180: the gf180mcuD setup, plus MOS width as a "critical"
# parallel property.  Parallel MOSFETs then merge only when their widths are equal, so a W8
# finger no longer matches 8 x W1 unit devices (it is reported as a property error).
source $::env(PDK_ROOT)/gf180mcuD/libs.tech/netgen/gf180mcuD_setup.tcl
foreach dev {nfet_03v3 pfet_03v3} {
    if {[lsearch $cells1 $dev] >= 0} { property "-circuit1 $dev" parallel {w critical} }
    if {[lsearch $cells2 $dev] >= 0} { property "-circuit2 $dev" parallel {w critical} }
}
