/* KEYPLAN - EMULATOR-ONLY test fixture: types scheduled keys into the BIOS keyboard buffer while
 * an unmodified program runs, so 86Box/DOSBox tests need no Windows key injection.
 * NEVER install on the real Tandy's card.
 *
 *   KEYPLAN plan.txt PROGRAM.EXE [args...]
 *
 * plan.txt: one key per line, "<tick> <hex>": BIOS ticks (18.2 a second) after the start, and
 * the BIOS key word (scan << 8 | ascii), e.g.  "550 3B00" = F1 after about 30 s,
 * "560 1C0D" = Enter, "570 2E00" = Alt+C, "580 4800" = Up, "590 011B" = Esc.
 * Build (small model, so the interrupt handler's DS is DGROUP):  wcl -ms -0 -bt=dos keyplan.c
 */
#include <stdio.h>
#include <stdlib.h>
#include <dos.h>
#include <i86.h>
#include <process.h>

#define MAXK 200
static unsigned s_tick[MAXK], s_key[MAXK];
static int s_n = 0, s_next = 0;
static volatile unsigned long s_now = 0;
static void (__interrupt __far *s_old)(void);

static void __interrupt __far on_tick(void) {
    s_now++;
    while (s_next < s_n && s_now >= s_tick[s_next]) {
        unsigned far *head = (unsigned far *)MK_FP(0x40, 0x1A);
        unsigned far *tail = (unsigned far *)MK_FP(0x40, 0x1C);
        unsigned t = *tail, nt = t + 2;
        if (nt >= 0x3E) nt = 0x1E;
        if (nt == *head) break;                      /* buffer full: try again next tick */
        *(unsigned far *)MK_FP(0x40, t) = s_key[s_next++];
        *tail = nt;
    }
    _chain_intr(s_old);
}

int main(int argc, char **argv) {
    FILE *f;
    int rc;
    if (argc < 3) { printf("KEYPLAN plan.txt PROGRAM [args]   (emulator-only test fixture)\n"); return 1; }
    f = fopen(argv[1], "r");
    if (!f) { printf("KEYPLAN: no %s\n", argv[1]); return 1; }
    while (s_n < MAXK && fscanf(f, "%u %x", &s_tick[s_n], &s_key[s_n]) == 2) s_n++;
    fclose(f);
    s_old = _dos_getvect(0x1C);
    _dos_setvect(0x1C, on_tick);
    rc = spawnv(P_WAIT, argv[2], (const char * const *)(argv + 2));
    _dos_setvect(0x1C, s_old);
    printf("KEYPLAN: %d of %d keys typed, %s returned %d\n", s_next, s_n, argv[2], rc);
    return rc;
}
