# the behaviour fixes to the flattened SRAM=0 source: (name, before, after)
FIXES = [
 ('VH', 'VW=8:VH=8\n', 'VW=8:VH=4\n', False),   # (absent from a NARROW=1 flatten)
 ('SHIP', '    LDA #$3B-(8-VH) DIV 2 ', '    LDA #$3B                ', False),   # (kept as it is in a NARROW=1 flatten: prep.py is told)
 ('BULLETCOL', """    LDX this_object_type
    LDA bullet_particle_colour_table-first_bullet_type,X
    STA particle_colour_table+particles_icer ; set the particle colour to match bullet
""", """    LDX this_object_type
    TXA                         ; (fix: a bullet move_bullet has just exploded is type &44, and the original reads &40 for it, the
    AND #$40                    ; operand of handle_triax's CMP #$40, &31 bytes past the table's start; a red bullet, &17, reads the
    BNE bullet_col_set          ; &20 of handle_crew_member's JSR, which still follows the table.  Plan 87: bit 6 is set only in
                                ; &44 of the types that come here; TXA, AND, BNE keep C and V as the original's LDA does)
    LDA bullet_particle_colour_table-first_bullet_type,X
.bullet_col_set
    STA particle_colour_table+particles_icer ; set the particle colour to match bullet
"""),
 ('NPCSPEED', """.L3A8F
    LDA current_object_rotator_low
""", """.L3A8F
    LDA #$1F                    ; (fix, plan 87: the original stores npc_speed = &1F first, so L3AA7's way out leaves &1F too;
    STA npc_speed               ; the ground source's rewrite of this routine stored it on L3AC5's way only)
    LDA current_object_rotator_low
"""),
 ('ENERGYC', """.gmf_none
    ASL A
    BCS L3554 ; is energy < &80 ?
""", """.gmf_none
    ASL A
    PHP                         ; (fix: the original's PHP ... PLP round flash_palette: the routine returns C = the energy's top
    BCS L3554 ; is energy < &80 ?   ; bit, which handle_hovering_robot's BCC tests; the CMP #$02 below must not reach it)
"""),
 ('ENERGYC2', """.gmf_pal
    STA this_object_palette
    RTS
""", """.gmf_pal
    STA this_object_palette
    PLP
    RTS
"""),
]
