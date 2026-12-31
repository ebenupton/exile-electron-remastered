.dws_wrap                                       ; this_object_x = 0, 1, &FE or &FF: the original's rolled loop, as it was (the
    LDA this_object_x                           ; 8-bit sums wrap: x = 1 accepts 0..2; x = 0, &FE, &FF accept nothing)
    CLC
    ADC #$02
    STA L2A85+1 ; self modifying code
    SBC #$02
    STA L2A81+1 ; self modifying code
    LDY #$EF
.dws_wn
    INY
    BEQ leave_supporting                        ; have we looked at all sixteen objects? if so, get out
    LDA background_objects_handler_lookup+179,Y
.L2A81
    CMP #$52 ; modified to be CMP #(this_object_x - 1)
    BCC dws_wn ; is the other object near us? if not, continue loop
.L2A85
    CMP #$54 ; modified to be CMP #(this_object_x + 2)
    BCS dws_wn ; is the other object near us? if not, continue loop
    TYA                                         ; an object does not support itself! (the original's test, here before the y
    ADC #$10                                    ; test: neither has a side effect.  C = 0 from the BCS)
    SBC current_object
    BEQ dws_wn
    SEC                                         ; dws_body wants C = 1
    JSR dws_body                                ; comes back with Y kept (A and X are the unrolled scan's reloads: not used here)
    JMP dws_wn
.leave_supporting
    JMP do_object_wall_collisions
.determine_what_supporting
    LDY this_object_y
    DEY
    STY L2A8C+1 ; self modifying code: this_object_y - 1 (dws_body's SBC has C = 1)
.dws_unp
    LDX #$05                                    ; (self-modified) the slot whose CMP the last scan made a BIT: put it back
    LDA #$CD                                    ; CMP abs
    STA dws_chain,X
    LDY current_object                          ; this object's own slot (0-15) never supports it: its CMP becomes a BIT, which
    LDX dws_off,Y                               ; leaves C = 0 for the BCC, so the slot is always passed over
    STX dws_unp+1
    LDA #$2C                                    ; BIT abs
    STA dws_chain,X
    LDX this_object_x
    DEX
    DEX                                         ; X = this_object_x - 2: CPX other: C = 1 iff other <= x - 2 (below the range)
    CPX #$FC
    BCS dws_wrap                                ; x = 0, 1, &FE, &FF (X = &FE, &FF, &FC, &FD): the rolled loop
    STX dws_rx+1
    TXA
    ADC #$03                                    ; (C = 0) A = this_object_x + 1: CMP other: C = 0 iff other >= x + 2 (above)
    STA dws_ra+1
.dws_chain
    CPX object_stack_x+0
    BCS dws_n1
    CMP object_stack_x+0                       ; (the opcode dws_unp and the patch above write: dws_chain+5+15*slot)
    BCC dws_n1
    LDY #$F0
    JSR dws_body
.dws_n1
    CPX object_stack_x+1
    BCS dws_n2
    CMP object_stack_x+1
    BCC dws_n2
    LDY #$F1
    JSR dws_body
.dws_n2
    CPX object_stack_x+2
    BCS dws_n3
    CMP object_stack_x+2
    BCC dws_n3
    LDY #$F2
    JSR dws_body
.dws_n3
    CPX object_stack_x+3
    BCS dws_n4
    CMP object_stack_x+3
    BCC dws_n4
    LDY #$F3
    JSR dws_body
.dws_n4
    CPX object_stack_x+4
    BCS dws_n5
    CMP object_stack_x+4
    BCC dws_n5
    LDY #$F4
    JSR dws_body
.dws_n5
    CPX object_stack_x+5
    BCS dws_n6
    CMP object_stack_x+5
    BCC dws_n6
    LDY #$F5
    JSR dws_body
.dws_n6
    CPX object_stack_x+6
    BCS dws_n7
    CMP object_stack_x+6
    BCC dws_n7
    LDY #$F6
    JSR dws_body
.dws_n7
    CPX object_stack_x+7
    BCS dws_n8
    CMP object_stack_x+7
    BCC dws_n8
    LDY #$F7
    JSR dws_body
.dws_n8
    CPX object_stack_x+8
    BCS dws_n9
    CMP object_stack_x+8
    BCC dws_n9
    LDY #$F8
    JSR dws_body
.dws_n9
    CPX object_stack_x+9
    BCS dws_n10
    CMP object_stack_x+9
    BCC dws_n10
    LDY #$F9
    JSR dws_body
.dws_n10
    CPX object_stack_x+10
    BCS dws_n11
    CMP object_stack_x+10
    BCC dws_n11
    LDY #$FA
    JSR dws_body
.dws_n11
    CPX object_stack_x+11
    BCS dws_n12
    CMP object_stack_x+11
    BCC dws_n12
    LDY #$FB
    JSR dws_body
.dws_n12
    CPX object_stack_x+12
    BCS dws_n13
    CMP object_stack_x+12
    BCC dws_n13
    LDY #$FC
    JSR dws_body
.dws_n13
    CPX object_stack_x+13
    BCS dws_n14
    CMP object_stack_x+13
    BCC dws_n14
    LDY #$FD
    JSR dws_body
.dws_n14
    CPX object_stack_x+14
    BCS dws_n15
    CMP object_stack_x+14
    BCC dws_n15
    LDY #$FE
    JSR dws_body
.dws_n15
    CPX object_stack_x+15
    BCS dws_n16
    CMP object_stack_x+15
    BCC dws_n16
    LDY #$FF
    JSR dws_body
.dws_n16
    JMP do_object_wall_collisions               ; (leave_supporting, for the unrolled scan)
.dws_off                                        ; the offset of each slot's CMP in dws_chain
    equb $05,$14,$23,$32,$41,$50,$5F,$6E,$7D,$8C,$9B,$AA,$B9,$C8,$D7,$E6
.consider_next_support                          ; every exit of the body: back to the scan that called it (Y = &F0 + slot still,
.dws_rx                                         ; as the original's INY needed)
    LDX #$00                                    ; (self-modified) this_object_x - 2
.dws_ra
    LDA #$00                                    ; (self-modified) this_object_x + 1
    RTS
.dws_body                                       ; Y = &F0 + slot, C = 1; the other's x is in range
.p_ws_body
    LDA background_objects_handler_lookup+214,Y
.L2A8C
    SBC #$53 ; modified to be SBC #(this_object_y - 1)
    CMP #$03
    BCS dws_ra ; is the other object near us? if not, continue loop (X is untouched: only A to reload)
