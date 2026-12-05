* NMOS gate capacitance vs Vg (D=S=B=0)
.include $PDK_ROOT/gf180mcuD/libs.tech/ngspice/design.ngspice
.lib $PDK_ROOT/gf180mcuD/libs.tech/ngspice/sm141064.ngspice typical
VG g 0 DC 2.0 AC 1
XC 0 g 0 0 nfet_03v3 w=10u l=10u
VGP gp 0 DC 2.0 AC 1
VNW nw 0 3.3
XCP nw gp nw nw pfet_03v3 w=10u l=10u
.control
let vv = 0
foreach v 1.0 1.5 1.7 2.0 2.3 2.5
 alter VG dc = $v
 alter VGP dc = $v
 ac lin 1 100k 100k
 print imag(-i(VG))/(2*3.14159*1e5*100) imag(-i(VGP))/(2*3.14159*1e5*100)
end
.endc
.end
