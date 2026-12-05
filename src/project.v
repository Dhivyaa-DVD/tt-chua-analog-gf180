/*
 * Copyright (c) 2026 Chua tapeout team
 * SPDX-License-Identifier: Apache-2.0
 *
 * Analog Chua oscillator (gm-C).  Blackbox: the design is a full-custom layout
 * (gds/tt_um_chua_analog_gf180.gds).  No clock is used; ui_in drives the static
 * current-steering DAC directly.  rst_n low clamps V1/V2/VL to the common-mode.
 */

`default_nettype none

(* blackbox *)
module tt_um_chua_analog_gf180 (
    input  wire       VGND,
    input  wire       VDPWR,    // 3.3v core power supply
    input  wire [7:0] ui_in,    // DAC code (static, asynchronous)
    output wire [7:0] uo_out,   // tied low
    input  wire [7:0] uio_in,   // unused
    output wire [7:0] uio_out,  // tied low
    output wire [7:0] uio_oe,   // tied low
    inout  wire [7:0] ua,       // ua[0]=V1 ua[1]=V2 ua[2]=VL ua[3]=bias
    input  wire       ena,      // unused
    input  wire       clk,      // unused: no clock required
    input  wire       rst_n     // low: clamp core to common mode
);

endmodule
