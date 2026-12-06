        org     EXTENSION_ORIGIN

large_glyph:
        moveq   #24,d3
        andi.w  #$ff,d0
        cmpi.w  #$80,d0
        bcs.s   .ascii
        movem.l d1-d2,-(sp)
        bsr.w   decode_pair
        tst.l   d0
        bmi.s   .invalid
        dc.w    $49fa
        dc.w    atlas-*
        adda.l  d0,a4
        movea.l a3,a5
        moveq   #24,d3
.draw:
        move.b  (a4),(a5)
        addq.l  #2,a4
        adda.w  #$2e,a5
        dbra    d3,.draw
        movem.l (sp)+,d1-d2
        rts
.invalid:
        movem.l (sp)+,d1-d2
        moveq   #$20,d0
        moveq   #24,d3
.ascii:
        dc.w    $60ff
        dc.l    ORIGINAL_LARGE_CONTINUATION-*

status_glyph:
        andi.w  #$ff,d0
        cmpi.w  #$80,d0
        bcs.s   .ascii
        movem.l d1-d2,-(sp)
        bsr.w   decode_pair
        tst.l   d0
        bmi.s   .invalid
        dc.w    $45fa
        dc.w    atlas-*
        adda.l  d0,a2
        adda.w  #50,a2
        moveq   #12,d1
.draw:
        move.b  (a2),(a3)
        addq.l  #2,a2
        adda.w  #$2e,a3
        dbra    d1,.draw
        movem.l (sp)+,d1-d2
        rts
.invalid:
        movem.l (sp)+,d1-d2
        moveq   #$20,d0
.ascii:
        movea.l ORIGINAL_STATUS_FONT(a6),a2
        subi.w  #$20,d0
        dc.w    $60ff
        dc.l    ORIGINAL_STATUS_CONTINUATION-*

; The scrolling log uses A2 for input and A0 for the current plane cell.
; FF still advances the log; FE follows the original control branch as well.
message_glyph:
        cmpi.b  #$80,d0
        bcs.s   .ascii
        cmpi.b  #$fe,d0
        bcc.s   .control
        movem.l d1-d2,-(sp)
        exg     a0,a2
        bsr.w   decode_pair
        exg     a0,a2
        movem.l (sp)+,d1-d2
        tst.l   d0
        bmi.s   .invalid
        dc.w    $49fa
        dc.w    atlas-*
        adda.l  d0,a4
        moveq   #24,d1
.draw:
        move.b  (a4),(a0)
        adda.w  d2,a0
        addq.l  #2,a4
        dbra    d1,.draw
        clr.w   d0
        dc.w    $60ff
        dc.l    ORIGINAL_MESSAGE_NEXT-*
.invalid:
        moveq   #$20,d0
.ascii:
        sub.b   d4,d0
        moveq   #24,d1
        dc.w    $60ff
        dc.l    ORIGINAL_MESSAGE_ASCII-*
.control:
        dc.w    $60ff
        dc.l    ORIGINAL_MESSAGE_CONTROL-*

notice_next:
        move.b  (a5)+,d0
        beq.s   .end
        cmpi.b  #$fe,d0
        bcc.s   .newline
        tst.b   d0
        bpl.s   .ascii
        movem.l d1-d2/a0/a4,-(sp)
        andi.w  #$ff,d0
        movea.l a5,a0
        bsr.w   decode_pair
        tst.l   d0
        bmi.s   .invalid
        dc.w    $49fa
        dc.w    atlas-*
        adda.l  d0,a4
        movea.l a1,a3
        moveq   #24,d1
.paint:
        move.b  (a4),(a3)
        addq.l  #2,a4
        adda.w  #$2e,a3
        dbra    d1,.paint
        movem.l (sp)+,d1-d2/a0/a4
        dc.w    $60ff
        dc.l    ORIGINAL_NOTICE_ADVANCE-*
.invalid:
        movem.l (sp)+,d1-d2/a0/a4
        moveq   #$20,d0
.ascii:
        dc.w    $60ff
        dc.l    ORIGINAL_NOTICE_ASCII-*
.newline:
        dc.w    $60ff
        dc.l    ORIGINAL_NOTICE_NEWLINE-*
.end:
        dc.w    $60ff
        dc.l    ORIGINAL_NOTICE_END-*

stats_glyph:
        cmpi.b  #$80,d1
        bcs.s   .ascii
        movem.l d0/d2,-(sp)
        moveq   #0,d0
        move.b  d1,d0
        bsr.w   decode_pair
        tst.l   d0
        bmi.s   .invalid
        dc.w    $4bfa
        dc.w    atlas-*
        adda.l  d0,a5
        adda.w  #50,a5
        movem.l (sp)+,d0/d2
        clr.w   d3
        moveq   #12,d2
.row:
        move.b  (a5),d1
        clr.b   (a1,d3.w)
        btst    #0,d0
        beq.s   .two
        move.b  d1,(a1,d3.w)
.two:
        clr.b   (a2,d3.w)
        btst    #1,d0
        beq.s   .three
        move.b  d1,(a2,d3.w)
.three:
        clr.b   (a3,d3.w)
        btst    #2,d0
        beq.s   .four
        move.b  d1,(a3,d3.w)
.four:
        clr.b   (a4,d3.w)
        btst    #3,d0
        beq.s   .next
        move.b  d1,(a4,d3.w)
.next:
        addq.l  #2,a5
        addi.w  #$50,d3
        dbra    d2,.row
        clr.w   d1
        dc.w    $60ff
        dc.l    ORIGINAL_STATS_ADVANCE-*
.invalid:
        movem.l (sp)+,d0/d2
        moveq   #$20,d1
.ascii:
        subi.w  #$20,d1
        adda.w  d1,a5
        dc.w    $60ff
        dc.l    ORIGINAL_STATS_ASCII-*

resident_get_table:
        lea     resident_get_table(pc),a0
        adda.l  #RESIDENT_TEXT_TABLE-resident_get_table,a0
        rts

resident_notice_table:
        lea     resident_notice_table(pc),a5
        adda.l  #RESIDENT_TEXT_TABLE-resident_notice_table,a5
        lsl.w   #1,d0
        dc.w    $60ff
        dc.l    ORIGINAL_NOTICE_LOOKUP-*

item_caption_next:
        move.b  (a1)+,d0
        beq.s   .end
        cmpi.b  #$fe,d0
        bcc.s   .newline
        tst.b   d0
        bpl.s   .ascii
        movem.l d1-d2/a0/a3-a4,-(sp)
        movea.l a1,a0
        andi.w  #$ff,d0
        bsr.w   decode_pair
        tst.l   d0
        bmi.s   .invalid
        dc.w    $47fa
        dc.w    atlas-*
        adda.l  d0,a3
        adda.w  #50,a3
        ; Saved A0 is after D1 and D2 in the MOVEM frame.
        movea.l 8(sp),a4
        moveq   #12,d1
.paint:
        move.b  (a3),(a4)
        addq.l  #2,a3
        adda.w  #$2e,a4
        dbra    d1,.paint
        movem.l (sp)+,d1-d2/a0/a3-a4
        clr.w   d0
        dc.w    $60ff
        dc.l    ORIGINAL_ITEM_ADVANCE-*
.invalid:
        movem.l (sp)+,d1-d2/a0/a3-a4
        moveq   #$20,d0
.ascii:
        dc.w    $60ff
        dc.l    ORIGINAL_ITEM_ASCII-*
.newline:
        dc.w    $60ff
        dc.l    ORIGINAL_ITEM_NEWLINE-*
.end:
        dc.w    $60ff
        dc.l    ORIGINAL_ITEM_END-*

; D0 is the current byte and A0 points to the next source byte.
; Return an atlas offset or -1 for a malformed pair/control byte.
decode_pair:
        cmpi.w  #$bf,d0
        bcc.s   .right
        moveq   #0,d1
        move.b  (a0),d1
        moveq   #0,d2
        bra.s   .index
.right:
        cmpi.w  #$fe,d0
        bcc.s   .invalid
        move.w  d0,d1
        moveq   #0,d0
        move.b  -2(a0),d0
        moveq   #1,d2
.index:
        subi.w  #$80,d0
        cmpi.w  #63,d0
        bcc.s   .invalid
        subi.w  #$bf,d1
        cmpi.w  #63,d1
        bcc.s   .invalid
        mulu.w  #63,d0
        add.w   d1,d0
        cmpi.w  #GLYPH_COUNT,d0
        bcc.s   .invalid
        mulu.w  #76,d0
        add.l   d2,d0
        rts
.invalid:
        moveq   #-1,d0
        rts

        ifd     NAMEPLATES
; D0/D1 are the origin of the stock nameplate and A0 is the saved hero name.
; Only select a new mask for stock names. Leave the party record itself intact.
party_name_draw:
        bsr.w   find_nameplate
        bne.s   .ascii
        moveq   #$52,d3
        sub.w   10(a4),d3
        lsr.w   #1,d3
        add.w   d3,d0
        movea.l (a6),a5
        lea     PARTY_NAME_BUFFER(a5),a2
        movea.l a2,a3
        moveq   #$4b,d2
.clear:
        clr.l   (a3)+
        dbra    d2,.clear
        lea     12(a4),a1
        moveq   #17,d2
.row:
        move.l  (a1)+,(a2)+
        move.l  (a1)+,(a2)+
        move.w  (a1)+,(a2)+
        addq.l  #4,a2
        dbra    d2,.row
        dc.w    $60ff
        dc.l    PARTY_NAME_BLIT-*
.ascii:
        movea.l a0,a1
        moveq   #-1,d2
        addq.w  #1,d2
        dc.w    $60ff
        dc.l    PARTY_NAME_ASCII-*

; The detail page already provides a cleared bitplane and a left-aligned origin.
detail_name_draw:
        movem.l d2-d4/a4,-(sp)
        bsr.s   find_nameplate
        bne.s   .ascii
        movea.l DETAIL_NAME_SCREEN(a6),a2
        adda.w  #$371,a2
        move.w  10(a4),d3
        lsr.w   #3,d3
        moveq   #10,d4
        sub.w   d3,d4
        subq.w  #1,d3
        lea     12(a4),a1
        moveq   #17,d2
.row:
        move.w  d3,d0
        movea.l a2,a3
.column:
        move.b  (a1)+,(a3)+
        dbra    d0,.column
        adda.w  d4,a1
        adda.w  #$50,a2
        dbra    d2,.row
        movem.l (sp)+,d2-d4/a4
        rts
.ascii:
        movem.l (sp)+,d2-d4/a4
        movea.l DETAIL_NAME_FONT(a6),a1
        movea.l DETAIL_NAME_SCREEN(a6),a2
        dc.w    $60ff
        dc.l    DETAIL_NAME_ASCII-*

; The zero flag is set on a match, with A4 pointing at the table entry.
find_nameplate:
        lea     find_nameplate(pc),a4
        adda.l  #NAMEPLATES-find_nameplate,a4
        move.w  #192,d3
find_detail_entry:
.entry:
        tst.b   (a4)
        beq.s   .missing
        movea.l a4,a1
        movea.l a0,a2
.compare:
        move.b  (a1)+,d2
        cmp.b   (a2)+,d2
        bne.s   .next
        tst.b   d2
        bne.s   .compare
        rts
.next:
        adda.w  d3,a4
        bra.s   .entry
.missing:
        moveq   #-1,d2
        rts

        ifd     DETAIL_ROLES
detail_role_lookup:
        adda.w  #$14,a0
        movem.l d2-d3/a2/a4,-(sp)
        lea     detail_role_lookup(pc),a4
        adda.l  #DETAIL_ROLES-detail_role_lookup,a4
        moveq   #48,d3
        bsr.s   find_detail_entry
        bne.s   .ready
        lea     24(a4),a0
.ready:
        movem.l (sp)+,d2-d3/a2/a4
        movea.l DETAIL_NAME_SCREEN(a6),a1
        dc.w    $60ff
        dc.l    DETAIL_ROLE_CONTINUATION-*
        endif

        ifd     SAVE_LABELS
save_label_lookup:
        move.w  #$126,d0
        add.w   d2,d0
        dc.w    $61ff
        dc.l    ORIGINAL_SAVE_LOOKUP-*
        movem.l d2-d3/a1-a2/a4,-(sp)
        lea     save_label_lookup(pc),a4
        adda.l  #SAVE_LABELS-save_label_lookup,a4
        moveq   #48,d3
        bsr.w   find_detail_entry
        bne.s   .ready
        lea     24(a4),a0
.ready:
        movem.l (sp)+,d2-d3/a1-a2/a4
        dc.w    $60ff
        dc.l    ORIGINAL_SAVE_DRAW-*
        endif

        ifd     LOG_NAMES
; The first four queue indices refer to the four live party name slots.
message_name_lookup:
        bsr.w   resident_get_table
        move.l  d1,-(sp)
        lsl.w   #1,d0
        move.w  d0,d1
        move.w  (a0,d0.w),d0
        lea     (a0,d0.w),a2
        cmpi.w  #8,d1
        bcc.s   .ready
        movem.l d2-d3/a0-a1/a4,-(sp)
        movea.l a2,a0
        lea     message_name_lookup(pc),a4
        adda.l  #LOG_NAMES-message_name_lookup,a4
        moveq   #48,d3
        bsr.w   find_detail_entry
        bne.s   .restore
        lea     24(a4),a2
        bra.s   .restore_registers
.restore:
        movea.l a0,a2
.restore_registers:
        movem.l (sp)+,d2-d3/a0-a1/a4
.ready:
        move.l  (sp)+,d1
        dc.w    $60ff
        dc.l    ORIGINAL_MESSAGE_DRAW-*
        endif

        ifd     TOWN_READ_SIZE
; The return path loads the town overlay into a stock-sized staging area.
; The translation extension already resides beyond the overlay at boot.
return_to_town_read_size:
        move.l  #$ffffff,d3
        move.l  a1,-(sp)
        lea     return_to_town_read_size(pc),a1
        adda.l  #TOWN_FILE_PATH-return_to_town_read_size,a1
        cmpa.l  4(a0),a1
        movea.l (sp)+,a1
        bne.s   .read
        move.l  #TOWN_READ_SIZE,d3
.read:
        dc.w    $60ff
        dc.l    ORIGINAL_DOS_READ-*
        endif

        endif

        ifd     SHARED_ATLAS
atlas   equ     SHARED_ATLAS
        else
atlas:
        incbin  "probe_atlas.bin"
        endif
