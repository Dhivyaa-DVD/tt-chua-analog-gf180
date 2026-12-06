* OTA transfer characteristics (typical, 27C) with the real bias network
.include $PDK_ROOT/gf180mcuD/libs.tech/ngspice/design.ngspice
.lib $PDK_ROOT/gf180mcuD/libs.tech/ngspice/sm141064.ngspice typical
.lib $PDK_ROOT/gf180mcuD/libs.tech/ngspice/sm141064.ngspice res_typical
.lib $PDK_ROOT/gf180mcuD/libs.tech/ngspice/sm141064.ngspice mimcap_typical
.include ../../netlist/tt_um_chua_analog_gf180.spice
VDD vdd 0 3.3
* bias reference copy, as in the netlist: 6 x ppolyf_u_1k W1/L40 in series into the 40-unit diode MREF
XRB0 vdd rb1 0 ppolyf_u_1k r_width=1u r_length=40u
XRB1 rb1 rb2 0 ppolyf_u_1k r_width=1u r_length=40u
XRB2 rb2 rb3 0 ppolyf_u_1k r_width=1u r_length=40u
XRB3 rb3 rb4 0 ppolyf_u_1k r_width=1u r_length=40u
XRB4 rb4 rb5 0 ppolyf_u_1k r_width=1u r_length=40u
XRB5 rb5 vbn 0 ppolyf_u_1k r_width=1u r_length=40u
XMREF vbn vbn 0 0 nfet_03v3 w=1u l=8u m=40
* R-OTA bias at code 128: I(idac) = (128 + 128) units at vbn, mirrored 11:1 to vbr
XMDAC ia vbn 0 0 nfet_03v3 w=1u l=8u m=256
XMPD ia ia vdd vdd pfet_03v3 w=4u l=4u m=11
XMPO vbr ia vdd vdd pfet_03v3 w=4u l=4u m=1
XMND vbr vbr 0 0 nfet_03v3 w=1u l=8u m=16
VCM vcm 0 1.98
VIN vin 0 1.98
.param dv=0
* each OTA: inp = vin, inn = vcm, output held at vcm by a 0V source (current measured)
XR  vin vcm oR  vbr vdd 0 ota_r
VOR oR vcm 0
XGB vin vcm oGB vbn vdd 0 ota_gb
VOGB oGB vcm 0
XDA vin vcm oDA vbn vdd 0 ota_da
VODA oDA vcm 0
XGA vin vcm oGA vbn vdd 0 ota_ga
VOGA oGA vcm 0
XGL vin vcm oGL vbn vdd 0 ota_gl
VOGL oGL vcm 0
* output conductance test: inputs at vcm, sweep the output
XR2 vcm vcm oR2 vbr vdd 0 ota_r
VOR2 oR2 0 1.98
.control
op
print v(vbn) v(vbr) v(ia) @m.xmref.m0[id]
dc VIN 1.38 2.58 0.005
* current INTO the output node from the OTA = current flowing from node through Vsource (+ to -) -> i(V) is current into + terminal
let iR = i(VOR)
let iGB = i(VOGB)
let iDA = i(VODA)
let iGA = i(VOGA)
let iGL = i(VOGL)
wrdata ota_dc.txt iR iGB iDA iGA iGL
dc VOR2 1.6 2.4 0.01
let iR2 = i(VOR2)
wrdata ota_gout.txt iR2
.endc
.end
