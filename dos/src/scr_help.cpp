// DeskMind - Help (F1, or DeskMind > Help): the pages of HELP.TXT, shown like the chat panel.
//
// HELP.TXT sits next to DESKMIND.EXE (plain text, CR LF, at most 74 columns is best):
//   @PAGE <name>        starts a page; its name labels a button at the bottom
//   # Heading           a heading line (blue)
//   anything else       text; long lines are word-wrapped
// Only one page is in memory at a time.  Everything (buttons, page index, line table, page text)
// lives in one exact DOS block taken when Help opens and freed when it closes: the near data
// segment is nearly full, and the far heap would keep the memory after Help closes.

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dos.h>

#include "app.h"
#include "scr.h"
#include "video.h"
#include "sys.h"

#define WIN_Y    ( SCR_Y )
#define WIN_H    ( SCR_H - 1 )
#define PX       6
#define PY       ( WIN_Y + 14 )
#define PW       628
#define ROWS     13
#define PH       ( 4 + ROWS * ROW_H )
#define TEXT_X   ( PX + 4 )
#define COLS     ( ( PW - 20 ) / 8 )           // 76 columns
#define WRAP     ( COLS - 2 )
#define MAX_PAGES 8
#define PAGE_MAX  8192u                         // bytes of one page (more is cut off, with a note)
#define MAX_LINES 900
#define ID_CLOSE  99

struct HLine { unsigned off; unsigned char len, heading; };
struct HelpMem {
  Widget ws[ MAX_PAGES + 1 ];
  long at[ MAX_PAGES ];                         // file offset of each page's first line
  char name[ MAX_PAGES ][ 16 ];
  char title[ 48 ];
  HLine ln[ MAX_LINES ];
  char text[ PAGE_MAX + 2 ];
};

static HelpMem far *H = 0;
static unsigned s_seg = 0;
static Form s_form;
static int s_npages = 0, s_page = 0, s_nl = 0, s_top = 0, s_cut = 0;
static int s_sbN = -1, s_sbTop = -1;

static void help_path( char *out ) { sprintf( out, "%sHELP.TXT", app_dir ); }

// ---------------------------------------------------------------- file

// Finds the @PAGE lines.  Returns the number of pages (0 = no file or no pages).
static int index_pages( void ) {
  char path[80];
  help_path( path );
  FILE *f = fopen( path, "rb" );
  if ( !f ) return 0;
  long starts[ MAX_PAGES ];
  int n = 0, bol = 1;
  long pos = 0;
  unsigned got;
  // Scan in big chunks (fgets costs ~1000 cycles a character with Watcom's library)
  while ( n < MAX_PAGES && ( got = (unsigned)fread( H->text, 1, PAGE_MAX, f ) ) > 0 ) {
    for ( unsigned i = 0; i < got && n < MAX_PAGES; i++ ) {
      if ( bol && H->text[i] == '@' ) starts[ n++ ] = pos + i;
      bol = H->text[i] == '\n';
    }
    pos += got;
  }
  int pages = 0;
  for ( int k = 0; k < n; k++ ) {
    char line[40];
    fseek( f, starts[k], SEEK_SET );
    if ( !fgets( line, sizeof( line ), f ) || strncmp( line, "@PAGE ", 6 ) ) continue;
    line[ strcspn( line, "\r\n" ) ] = 0;
    H->at[ pages ] = ftell( f );
    _fstrncpy( H->name[ pages ], line + 6, 15 );
    H->name[ pages ][ 15 ] = 0;
    pages++;
  }
  fclose( f );
  return pages;
}

static void add_line( unsigned off, unsigned len, int heading ) {
  if ( s_nl >= MAX_LINES ) { s_cut = 1; return; }
  H->ln[ s_nl ].off = off;
  H->ln[ s_nl ].len = (unsigned char)len;
  H->ln[ s_nl ].heading = (unsigned char)heading;
  s_nl++;
}

// Reads page p and word-wraps it into the line table
static void load_page( int p ) {
  s_nl = 0; s_top = 0; s_cut = 0; s_page = p;
  char path[80];
  help_path( path );
  FILE *f = fopen( path, "rb" );
  unsigned n = 0;
  if ( f ) {
    fseek( f, H->at[p], SEEK_SET );
    n = (unsigned)fread( H->text, 1, PAGE_MAX, f );
    fclose( f );
  }
  char far *t = H->text;
  // The page ends where the next one starts
  for ( unsigned i = 0; i + 6 <= n; i++ )
    if ( ( i == 0 || t[i-1] == '\n' ) && t[i] == '@' && !_fmemcmp( t + i, "@PAGE ", 6 ) ) { n = i; break; }
  if ( n == PAGE_MAX ) s_cut = 1;
  for ( unsigned i = 0; i < n; i++ ) if ( t[i] == '\t' ) t[i] = ' ';
  unsigned i = 0;
  while ( i < n ) {
    unsigned end = i;
    while ( end < n && t[end] != '\n' ) end++;
    unsigned len = end;
    while ( len > i && ( t[len-1] == '\r' || t[len-1] == ' ' ) ) len--;
    int heading = len - i >= 2 && t[i] == '#' && t[i+1] == ' ';
    unsigned s = heading ? i + 2 : i;
    if ( len == s ) add_line( s, 0, 0 );
    while ( s < len ) {                          // wrap at the last space that fits
      unsigned take = len - s;
      if ( take > WRAP ) {
        take = WRAP;
        while ( take > WRAP / 2 && t[ s + take ] != ' ' ) take--;
        if ( t[ s + take ] != ' ' ) take = WRAP;
      }
      add_line( s, take, heading );
      s += take;
      while ( s < len && t[s] == ' ' ) s++;
    }
    i = end + 1;
  }
  while ( s_nl && H->ln[ s_nl - 1 ].len == 0 ) s_nl--;   // no trailing blank lines
  if ( s_cut && s_nl < MAX_LINES ) {
    static const char more[] = "(The rest of this page did not fit.)";
    if ( n + sizeof( more ) <= PAGE_MAX + 2 ) {
      _fmemcpy( t + n, more, sizeof( more ) - 1 );
      add_line( n, sizeof( more ) - 1, 0 );
    }
  }
  sprintf( H->title, "Help - %.15s  (page %d of %d)", H->name[p], p + 1, s_npages );
}

// ---------------------------------------------------------------- drawing

static int max_top( void ) { return s_nl > ROWS ? s_nl - ROWS : 0; }

static void draw_row( int r ) {
  int i = s_top + r, y = PY + 2 + r * ROW_H, c = 0;
  gui_mouse_hide( );
  vid_hline( PX + 2, PX + PW - 15, y, WHITE );
  vid_hline( PX + 2, PX + PW - 15, y + 9, WHITE );
  vid_fill( PX + 2, y + 1, 2, 8, WHITE );
  if ( i < s_nl ) {
    HLine far &d = H->ln[i];
    unsigned char fg = d.heading ? BLUE : BLACK;
    for ( ; c < d.len && c < COLS; c++ ) vid_char( TEXT_X + c * 8, y + 1, (unsigned char)H->text[ d.off + c ], fg, WHITE );
  }
  for ( ; c < COLS; c++ ) vid_char( TEXT_X + c * 8, y + 1, ' ', BLACK, WHITE );
  gui_mouse_show( );
}

static void draw_scroll( int force ) {
  if ( !force && s_sbN == s_nl && s_sbTop == s_top ) return;
  s_sbN = s_nl; s_sbTop = s_top;
  gui_mouse_hide( );
  ui_scrollbar( PX + PW - 12, PY + 1, PH - 2, s_nl, ROWS, s_top );
  gui_mouse_show( );
}

static void draw_panel( void ) {
  for ( int r = 0; r < ROWS; r++ ) draw_row( r );
  draw_scroll( 1 );
}

static void set_top( int top ) {
  if ( top > max_top( ) ) top = max_top( );
  if ( top < 0 ) top = 0;
  if ( top == s_top ) return;
  int d = top - s_top;
  s_top = top;
  if ( d > 0 && d < ROWS ) {
    gui_mouse_hide( );
    vid_scroll_up( PX + 2, PY + 2, PW - 16, ROWS * ROW_H, d * ROW_H, WHITE );
    gui_mouse_show( );
    for ( int r = ROWS - d; r < ROWS; r++ ) draw_row( r );
  }
  else if ( d < 0 && -d < ROWS ) {
    gui_mouse_hide( );
    vid_scroll_down( PX + 2, PY + 2, PW - 16, ROWS * ROW_H, -d * ROW_H, WHITE );
    gui_mouse_show( );
    for ( int r = 0; r < -d; r++ ) draw_row( r );
  }
  else draw_panel( );
  draw_scroll( 0 );
}

static void help_scrolled( void *, int top, int ) { set_top( top ); }

void help_draw( void ) {
  if ( !H ) return;
  // H->title is far; ui_window takes a near-or-far char* in the large model
  ui_window( 0, WIN_Y, 640, WIN_H, H->title, 1 );
  gui_mouse_hide( );
  ui_sunken( PX, PY, PW, PH, WHITE );
  gui_mouse_show( );
  draw_panel( );
  s_form.x = 0; s_form.y = WIN_Y;
  for ( int i = 0; i < s_form.n; i++ ) form_draw_widget( &s_form, i );
  app_status( "F1 Help   PgUp/PgDn or the scroll bar scroll   the buttons change the page   Esc closes" );
}

// ---------------------------------------------------------------- open / close / events

void help_close( void ) {
  if ( s_seg ) _dos_freemem( s_seg );
  s_seg = 0; H = 0;
}

int help_open( int page ) {
  if ( !H ) {
    unsigned seg;
    if ( _dos_allocmem( (unsigned)( ( sizeof( HelpMem ) + 15ul ) >> 4 ), &seg ) ) {
      msg_box( "Help", "Not enough memory for Help.", "OK" );
      return 1;
    }
    s_seg = seg;
    H = (HelpMem far *)MK_FP( seg, 0 );
    _fmemset( H->ws, 0, sizeof( H->ws ) );
    s_npages = index_pages( );
    if ( !s_npages ) {
      help_close( );
      char t[140];
      sprintf( t, "HELP.TXT is missing from %s (it comes with DESKMIND.EXE).", app_dir[0] ? app_dir : "this folder" );
      msg_box( "Help", t, "OK" );
      return 1;
    }
    // One button per page, then Close, along the bottom like the chat's
    int n = s_npages + 1, gap = 4;
    int w = ( PW - gap * ( n - 1 ) ) / n;
    if ( w > 100 ) w = 100;
    for ( int k = 0; k < n; k++ ) {
      Widget far &b = H->ws[k];
      b.type = W_BUTTON; b.x = PX - 6 + k * ( w + gap ); b.y = PH + 3; b.w = w; b.h = 14;
      b.id = k < s_npages ? k + 1 : ID_CLOSE;
      b.text = k < s_npages ? H->name[k] : "Close";
      if ( k == s_npages ) b.flags = WF_CANCEL;
    }
    form_init( &s_form, "", 0, WIN_Y, 640, WIN_H, H->ws, n );
  }
  if ( page < 0 || page >= s_npages ) page = 0;
  load_page( page );
  s_form.focus = page;
  s_sbN = -1;
  return 0;
}

int help_event( Event *e ) {
  if ( !H ) return CMD_BACK;
  if ( e->type == EV_KEY ) {
    switch ( e->key ) {
      case K_PGUP: set_top( s_top - ( ROWS - 1 ) ); return CMD_NONE;
      case K_PGDN: set_top( s_top + ( ROWS - 1 ) ); return CMD_NONE;
      case K_UP:   set_top( s_top - 1 ); return CMD_NONE;
      case K_DOWN: set_top( s_top + 1 ); return CMD_NONE;
      case K_HOME: set_top( 0 ); return CMD_NONE;
      case K_END:  set_top( max_top( ) ); return CMD_NONE;
    }
  }
  if ( e->type == EV_DOWN && ui_hit( e->x, e->y, PX, PY, PW, PH ) ) {
    if ( e->x >= PX + PW - 12 )
      sb_track( PX + PW - 12, PY + 1, PH - 2, s_nl, ROWS, s_top, ROWS - 1, e->x, e->y, help_scrolled, 0 );
    return CMD_NONE;
  }
  int id = form_event( &s_form, e );
  if ( id == ID_CLOSE || id < 0 ) return CMD_BACK;
  if ( id >= 1 && id <= s_npages && id - 1 != s_page ) {
    load_page( id - 1 );
    help_draw( );
  }
  return CMD_NONE;
}
