.leave_supporting
    JMP do_object_wall_collisions
.determine_what_supporting
    LDA this_object_x
    CLC
    ADC #$02
    STA L2A85+1 ; self modifying code
    SBC #$02
    STA L2A81+1 ; self modifying code
    LDY this_object_y
    DEY
    DEY
    STY L2A8C+1 ; self modifying code
    LDY #$EF                                    ; (section 20, branch sense: into consider_next_support's INY: Y = $F0, N = 1, Z = 0 as the BNE left them; no taken branch)
.consider_next_support
    INY
    BEQ leave_supporting                        ; have we looked at all sixteen objects? if so, get out
.p_ws_body
    LDA background_objects_handler_lookup+179,Y
.L2A81
    CMP #$52 ; modified by &2a6e to be CMP #(this_object_x - 2)
    BCC consider_next_support ; is the other object near us? if not, continue loop
.L2A85
    CMP #$54 ; modified by &2a69 to be CMP #(this_object_x + 2)
    BCS consider_next_support ; is the other object near us? if not, continue loop
    LDA background_objects_handler_lookup+214,Y
.L2A8C
    SBC #$53
    CMP #$03 ; modified by &2a75 to be CMP #(this_object_y - 2)
    BCS consider_next_support ; is the other object near us? if not, continue loop
    TYA
    ADC #$10
    SBC current_object                          ; an object does not support itself!
    BEQ consider_next_support                   ; in reach (31 bytes back): the self case is the common one, now one taken branch
