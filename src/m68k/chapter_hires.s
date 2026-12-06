; The stock narrator still animates its original 320-pixel bitmap. The
; interlaced display presents the same pixels beside full-size opening glyphs.
CHAPTER_PITCH   equ 88
CHAPTER_ROWS    equ 548
CHAPTER_PLANE   equ CHAPTER_PITCH*CHAPTER_ROWS
CHAPTER_ODD     equ $5e400
CHAPTER_EVEN    equ $5ee00
CHAPTER_MASK    equ $60000
CHAPTER_CHIP    equ $b0800
CHAPTER_NATIVE  equ $5f58

chapter_begin:
        moveq   #50,d0
        dc.w    $61ff
        dc.l    $2612-*
        bsr.w   chapter_install
        dc.w    $61ff
        dc.l    $2376-*
        dc.w    $60ff
        dc.l    $233c-*

chapter_install:
        movem.l d0-d7/a0-a6,-(sp)
        move.l  (a6),d0
        addi.l  #CHAPTER_CHIP,d0
        lea     chapter_display(pc),a0
        move.l  d0,(a0)
        movea.l d0,a0
        adda.l  #CHAPTER_MASK,a0
        move.w  #CHAPTER_PLANE/4-1,d1
.clear:
        clr.l   (a0)+
        dbra    d1,.clear
        ; Build both copper fields before enabling the new display.
        movea.l d0,a3
        adda.l  #CHAPTER_ODD,a3
        movea.l d0,a4
        adda.l  #CHAPTER_EVEN,a4
        moveq   #0,d7
        bsr.w   chapter_copper
        exg     a3,a4
        moveq   #CHAPTER_PITCH,d7
        bsr.w   chapter_copper
        moveq   #0,d0
        moveq   #0,d1
        moveq   #44,d2
        move.w  #274,d3
        moveq   #8,d4
        bsr.w   chapter_copy_rect
        lea     chapter_ready(pc),a0
        st      (a0)
        move.l  chapter_display(pc),d0
        addi.l  #CHAPTER_ODD,d0
        move.l  d0,$dff080.l
        movem.l (sp)+,d0-d7/a0-a6
        rts

; A3 is the field being built, A4 the following field, D7 its line offset.
chapter_copper:
        movea.l (a6),a0
        lea     CHAPTER_NATIVE(a0),a0
        movea.l a3,a1
        move.w  #$22f,d0
.copy:
        move.l  (a0)+,(a1)+
        dbra    d0,.copy
        move.w  #1,2(a3)
        move.w  #$0ec9,$e(a3)
        move.w  #$02bf,$92(a3)
        move.w  #$d0,$85e(a3)
        move.w  #CHAPTER_PITCH,$866(a3)
        move.w  #CHAPTER_PITCH,$86a(a3)
        move.w  #$8214,$8b2(a3)
        move.w  #$ffdf,$8b4(a3)
        move.w  #$0204,$8be(a3)
        move.l  chapter_display(pc),d0
        add.l   d7,d0
        lea     $86c(a3),a1
        moveq   #7,d2
.pointer:
        swap    d0
        move.w  d0,2(a1)
        swap    d0
        move.w  d0,6(a1)
        addq.l  #8,a1
        addi.l  #CHAPTER_PLANE,d0
        dbra    d2,.pointer
        move.l  a4,d0
        move.w  #$80,$8c0(a3)
        swap    d0
        move.w  d0,$8c2(a3)
        swap    d0
        move.w  #$82,$8c4(a3)
        move.w  d0,$8c6(a3)
        move.l  #$fffffffe,$8c8(a3)
        rts

; D0: start byte relative to the first displayed byte, D1: source row,
; D2: byte count, D3: row count, D4: number of planes.
chapter_copy_rect:
        movem.l d0-d7/a0-a6,-(sp)
        lea     chapter_expand(pc),a5
        movea.l $1f2(a6),a0
        adda.w  #$412,a0
        adda.w  d0,a0
        move.w  d1,d5
        mulu.w  #80,d5
        adda.l  d5,a0
        movea.l chapter_display(pc),a1
        add.w   d0,d0
        adda.w  d0,a1
        mulu.w  #CHAPTER_PITCH*2,d1
        adda.l  d1,a1
        movea.l a1,a2
        adda.l  #CHAPTER_MASK,a2
        subq.w  #1,d4
        moveq   #1,d7
.plane:
        movem.l d3/a0-a2,-(sp)
        subq.w  #1,d3
.row:
        movem.l a0-a2,-(sp)
        move.w  d2,d5
        subq.w  #1,d5
.byte:
        moveq   #0,d6
        move.b  (a0)+,d6
        add.w   d6,d6
        move.w  (a5,d6.w),d6
        move.w  d6,d0
        move.w  (a2),d1
        tst.b   d7
        beq.s   .other_plane
        or.w    d1,d0
        or.w    CHAPTER_PITCH(a2),d6
        bra.s   .store
.other_plane:
        not.w   d1
        and.w   d1,d0
        move.w  CHAPTER_PITCH(a2),d1
        not.w   d1
        and.w   d1,d6
.store:
        move.w  d6,CHAPTER_PITCH(a1)
        move.w  d0,(a1)+
        addq.l  #2,a2
        dbra    d5,.byte
        movem.l (sp)+,a0-a2
        adda.w  #80,a0
        adda.w  #CHAPTER_PITCH*2,a1
        adda.w  #CHAPTER_PITCH*2,a2
        dbra    d3,.row
        movem.l (sp)+,d3/a0-a2
        adda.l  #$55a0,a0
        adda.l  #CHAPTER_PLANE,a1
        moveq   #0,d7
        dbra    d4,.plane
        movem.l (sp)+,d0-d7/a0-a6
        rts

chapter_portrait:
        movem.l d0-d4,-(sp)
        move.w  $2c(a6),d0
        cmp.w   $2e(a6),d0
        bne.s   .changed
        move.w  $30(a6),d0
        cmp.w   $32(a6),d0
        beq.s   .stock
.changed:
        dc.w    $61ff
        dc.l    $90fa-*
        tst.b   chapter_ready(pc)
        beq.s   .finish
        dc.w    $61ff
        dc.l    $7778-*
        ; Both portrait rectangles use the same horizontal band.
        move.w  $28(a6),d0
        addi.w  #171,d0
        lsr.w   #4,d0
        add.w   d0,d0
        subi.w  #18,d0
        move.w  $2a(a6),d1
        addi.w  #31,d1
        moveq   #8,d2
        moveq   #76,d3
        moveq   #4,d4
        bsr.w   chapter_copy_rect
        bra.s   .finish
.stock:
        dc.w    $61ff
        dc.l    $90fa-*
.finish:
        dc.w    $61ff
        dc.l    $8b3a-*
        movem.l (sp)+,d0-d4
        dc.w    $60ff
        dc.l    $7fbe-*

; Full opening glyph, three 16-bit words per row. Keep the subtitle mask
; separate so the portrait can update behind the existing subtitle.
chapter_draw_glyph:
        mulu.w  #288,d0
.atlas_base:
        lea     .atlas_base(pc),a0
        adda.l  #chapter_glyphs-.atlas_base,a0
        adda.l  d0,a0
        moveq   #0,d0
        move.w  $4a(a6),d0
        subi.w  #144,d0
        bcs.s   .done
        add.w   d0,d0
        cmpi.w  #678,d0
        bhi.s   .done
        move.w  d0,d4
        andi.w  #7,d4
        lsr.w   #3,d0
        moveq   #0,d1
        move.w  $4c(a6),d1
        add.w   d1,d1
        cmpi.w  #CHAPTER_ROWS-24,d1
        bhi.s   .done
        move.w  #CHAPTER_ROWS,d3
        sub.w   d1,d3
        cmpi.w  #48,d3
        bls.s   .rows_ready
        moveq   #48,d3
.rows_ready:
        subq.w  #1,d3
        mulu.w  #CHAPTER_PITCH,d1
        add.l   d0,d1
        movea.l chapter_display(pc),a1
        adda.l  d1,a1
        movea.l a1,a4
        adda.l  #CHAPTER_MASK,a4
        move.l  #CHAPTER_PLANE,d2
.row:
        move.l  (a0),d6
        addq.l  #6,a0
        lsr.l   d4,d6
        beq.s   .next
        or.l    d6,(a4)
        or.l    d6,(a1)
        not.l   d6
        movea.l a1,a2
        moveq   #6,d7
.other:
        adda.l  d2,a2
        and.l   d6,(a2)
        dbra    d7,.other
.next:
        adda.w  #CHAPTER_PITCH,a1
        adda.w  #CHAPTER_PITCH,a4
        dbra    d3,.row
.done:
        rts

chapter_release:
        movem.l d0/a0/a2,-(sp)
        lea     chapter_display(pc),a2
        tst.l   (a2)
        beq.s   .done
        lea     chapter_ready(pc),a0
        sf      (a0)
        clr.l   (a2)
        move.w  #$0180,$dff096.l
        movea.l (a6),a0
        lea     CHAPTER_NATIVE(a0),a0
        move.l  a0,$dff080.l
        clr.w   $dff088.l
        move.w  #$0200,$dff100.l
        move.w  #$8180,$dff096.l
.done:
        movem.l (sp)+,d0/a0/a2
        rts

chapter_display:
        dc.l    0
chapter_ready:
        dc.w    0
chapter_expand:
        incbin  "chapter_expand.bin"
