        org     $90800

town_text:
        move.l  d0,-(sp)
        andi.l  #$fff,d0
        cmpi.l  #1000,d0
        bcc.s   .stock
        lsl.l   #2,d0
        lea     text_directory(pc),a0
        move.l  (a0,d0.l),d0
        beq.s   .stock
        lea     text_directory(pc),a0
        adda.l  d0,a0
        move.l  (sp)+,d0
        rts
.stock:
        move.l  (sp)+,d0
        move.l  d0,-(sp)
        andi.l  #$fff,d0
        dc.w    $60ff
        dc.l    $69dc-*

town_title_name:
        bsr.s   translate_label
        move.l  a0,-(sp)
        lea     $1895(a6),a1
        dc.w    $60ff
        dc.l    $202e-*

town_roster_name:
        bsr.s   translate_label
        move.w  $1908(a6),d0
        addq.w  #1,d0
        dc.w    $60ff
        dc.l    $56ce-*

town_character_title:
        bsr.s   translate_label
        lea     $1895(a6),a1
        movea.l a1,a2
        dc.w    $60ff
        dc.l    $7966-*

town_party_balance_name:
        movea.l a0,a5              ; Numeric balance stays in the original hero record.
        bsr.s   translate_label
        movea.l a0,a4
        moveq   #0,d0
        dc.w    $60ff
        dc.l    $5760-*

town_party_menu_name:
        bsr.s   translate_label
        move.w  $1908(a6),d0
        addq.w  #1,d0
        dc.w    $60ff
        dc.l    $57ba-*

town_hero_panel_name:
        move.l  a0,-(sp)
        bsr.s   translate_label
        jsr     ($4f6c-$dee8,a6)
        movea.l (sp)+,a0
        move.w  $9e(a0),d0
        dc.w    $60ff
        dc.l    $4f40-*

town_item_name:
        cmpi.w  #$100,d0
        bcc.s   .stock
        lsl.w   #1,d0
        lea     item_names(pc),a0
        adda.w  (a0,d0.w),a0
        rts
.stock:
        lsl.w   #1,d0
        movea.l $21e(a6),a0
        dc.w    $60ff
        dc.l    $69f0-*

translate_label:
        movem.l d0/a1-a2,-(sp)
        lea     title_names(pc),a1
.entry:
        tst.b   (a1)
        beq.s   .resume
        movea.l a0,a2
.compare:
        move.b  (a1)+,d0
        cmp.b   (a2)+,d0
        bne.s   .skip
        tst.b   d0
        bne.s   .compare
        movea.l a1,a0
        bra.s   .resume
.skip:
        tst.b   d0
        beq.s   .skip_translation
.skip_source:
        tst.b   (a1)+
        bne.s   .skip_source
.skip_translation:
        tst.b   (a1)+
        bne.s   .skip_translation
        bra.s   .entry
.resume:
        movem.l (sp)+,d0/a1-a2
        rts

town_water_grams:
        move.b  $c(a2),d0
        mulu.w  #10,d0
        jsr     ($6892-$dee8,a6)
        jsr     ($6978-$dee8,a6)
        lea     ($9ace-$dee8,a6),a3
.skip:
        cmpi.b  #$20,(a3)+
        beq.s   .skip
        subq.l  #1,a3
.digit:
        move.b  (a3)+,(a1)+
        bne.s   .digit
        subq.l  #1,a1
        dc.w    $60ff
        dc.l    $5164-*

town_row_label:
        cmpi.b  #'-',(a0)
        bne.s   .ready
        bsr.w   translate_label
.ready:
        move.w  d0,d5
        movea.l a0,a1
        lea     $60c(a6),a0
        dc.w    $60ff
        dc.l    $70ec-*

refresh_pair:
        move.b  (a0)+,d0
        cmp.b   (a1)+,d0
        bne.s   .redraw
        tst.b   d0
        bmi.s   .redraw
        dc.w    $60ff
        dc.l    $7494-*
.redraw:
        dc.w    $60ff
        dc.l    $748a-*

refresh_title:
        move.b  (a0)+,d0
        cmp.b   (a1)+,d0
        bne.s   .redraw
        tst.b   d0
        bmi.s   .redraw
        dc.w    $60ff
        dc.l    $74f4-*
.redraw:
        dc.w    $60ff
        dc.l    $74ea-*

draw_pair:
        move.w  #$4a,-(sp)
        bra.s   draw_glyph

draw_title:
        move.w  #$22,-(sp)

draw_glyph:
        moveq   #24,d3
        andi.w  #$ff,d0
        cmpi.w  #$80,d0
        bcs.s   .ascii
        cmpi.w  #$bf,d0
        bcc.s   .right
        move.w  d2,-(sp)
        moveq   #0,d3
        move.b  (a0),d3
        moveq   #0,d2
        bra.s   .lookup
.right:
        cmpi.w  #$fe,d0
        bcc.s   .blank
        move.w  d2,-(sp)
        move.w  d0,d3
        moveq   #0,d0
        move.b  -2(a0),d0
        moveq   #1,d2
.lookup:
        subi.w  #$80,d0
        cmpi.w  #63,d0
        bcc.s   .bad_pair
        subi.w  #$bf,d3
        cmpi.w  #63,d3
        bcc.s   .bad_pair
        mulu.w  #63,d0
        add.w   d3,d0
        cmpi.w  #GLYPH_COUNT,d0
        bcc.s   .bad_pair
        mulu.w  #50,d0
        add.l   d2,d0
.glyph_base:
        lea     .glyph_base(pc),a4
        adda.l  #glyphs-.glyph_base,a4
        adda.l  d0,a4
        move.w  (sp)+,d2
        movea.l a3,a5
        moveq   #24,d3
.copy:
        move.b  (a4),(a5)
        addq.l  #2,a4
        adda.w  (sp),a5
        dbra    d3,.copy
        addq.l  #2,sp
        rts
.bad_pair:
        move.w  (sp)+,d2
.blank:
        moveq   #$20,d0
        moveq   #24,d3
.ascii:
        cmpi.w  #$22,(sp)+
        beq.s   .title_ascii
        dc.w    $60ff
        dc.l    $74b2-*
.title_ascii:
        dc.w    $60ff
        dc.l    $7506-*

town_control:
        ; A9 followed by a valid trail belongs to a two-byte glyph.
        ; Otherwise it is the stock item-name marker.
        cmpi.b  #$a9,(a1)
        bne.s   .copy
        cmpi.b  #$bf,1(a1)
        bcs.s   .item
        cmpi.b  #$fe,1(a1)
        bcs.s   .copy
.item:
        addq.l  #1,a1
        dc.w    $60ff
        dc.l    $71a8-*
.copy:
        dc.w    $60ff
        dc.l    $71be-*

interlude_measure:
        cmpi.w  #$80,d0
        bcs.s   .stock
        cmpi.w  #$bf,d0
        bcc.s   .stock
        cmpi.b  #$bf,(a0)
        bcs.s   .stock
        cmpi.b  #$fe,(a0)
        bcc.s   .stock
        addq.l  #1,a0
        addi.w  #INTERLUDE_WIDTH,d1
        dc.w    $60ff
        dc.l    $8f48-*
.stock:
        cmpi.w  #$20,d0
        bcs.s   .end_line
        cmpi.w  #$5b,d0
        dc.w    $60ff
        dc.l    $8f7a-*
.end_line:
        dc.w    $60ff
        dc.l    $8f8e-*

interlude_draw:
        cmpi.w  #$80,d0
        bcs.s   .stock
        cmpi.w  #$bf,d0
        bcc.s   .skip
        cmpi.b  #$bf,(a0)
        bcs.s   .skip
        cmpi.b  #$fe,(a0)
        bcc.s   .skip
        moveq   #0,d1
        move.b  (a0)+,d1
        subi.w  #$80,d0
        mulu.w  #63,d0
        subi.w  #$bf,d1
        add.w   d1,d0
        cmpi.w  #INTERLUDE_GLYPHS,d0
        bcc.s   .skip
        bsr.s   interlude_compose
        clr.l   $46(a6)
        move.w  #7,$44(a6)
.skip:
        dc.w    $60ff
        dc.l    $8eb6-*
.stock:
        subi.w  #$20,d0
        dc.w    $61ff
        dc.l    $900c-*
        dc.w    $60ff
        dc.l    $8eb2-*

interlude_compose:
        movem.l d0-d7/a0-a6,-(sp)
        tst.b   chapter_ready(pc)
        beq.s   .lowres
        bsr.w   chapter_draw_glyph
        bra.s   .advance
.lowres:
        bsr.s   interlude_color
        mulu.w  #26,d0
.subtitle_base:
        lea     .subtitle_base(pc),a0
        adda.l  #interlude_glyphs-.subtitle_base,a0
        adda.l  d0,a0
        movea.l $1fe(a6),a1
        moveq   #12,d0
.copy:
        move.w  (a0)+,(a1)+
        clr.w   (a1)+
        dbra    d0,.copy
        move.w  #$b5,d0
.clear:
        clr.w   (a1)+
        dbra    d0,.clear
        move.w  #2,$4e(a6)
        movea.l $1fe(a6),a1
        movea.l a1,a2
        movea.l $1f2(a6),a0
        adda.w  #$400,a0
        movem.w $4a(a6),d0-d7
        suba.l  a3,a3
        bclr.b  #7,$5a(a6)
        dc.w    $61ff
        dc.l    $76d4-*
.advance:
        addi.w  #INTERLUDE_WIDTH,$4a(a6)
        movem.l (sp)+,d0-d7/a0-a6
        rts

; AGA chapter copper list, COLOR01 in banks 0 high and low nibbles.
interlude_color:
        movea.l (a6),a5
        cmpi.w  #$0182,$5f64(a5)
        bne.s   .done
        cmpi.w  #$0182,$5fe8(a5)
        bne.s   .done
        lea     interlude_palette(pc),a4
        tst.w   (a4)
        bne.s   .write
        st      (a4)
        move.w  $5f66(a5),2(a4)
        move.w  $5fea(a5),4(a4)
.write:
        move.w  #$0ec9,$5f66(a5)
        move.w  #$02bf,$5fea(a5)
.done:
        rts

interlude_leave:
        bsr.w   chapter_release
        movem.l a4-a5,-(sp)
        lea     interlude_palette(pc),a4
        tst.w   (a4)
        beq.s   .resume
        movea.l (a6),a5
        move.w  2(a4),$5f66(a5)
        move.w  4(a4),$5fea(a5)
        clr.w   (a4)
.resume:
        movem.l (sp)+,a4-a5
        sf      $3a(a6)
        move.w  #$ffff,$34(a6)
        rts

interlude_palette:
        dc.w    0,0,0

        even
        include "chapter_hires.s"
title_names:
        incbin  "town_title_names.bin"
        even
item_names:
        incbin  "town_item_names.bin"
        even
text_directory:
        incbin  "town_text.bin"
        even
interlude_glyphs:
        incbin  "interlude_glyphs.bin"
glyphs:
        incbin  "glyphs.bin"
chapter_glyphs:
        incbin  "chapter_glyphs.bin"

