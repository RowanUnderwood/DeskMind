// DeskMind - picture jobs on MindServer and the Create progress box.  See gen.h.

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "app.h"
#include "gen.h"
#include "video.h"
#include "sys.h"
#include "cfg.h"
#include "net.h"

#define GEN_TRIES  3                 // reconnects of a dropped job stream

// ---------------------------------------------------------------- progress box

static int s_px, s_py, s_pw = 400, s_ph = 50;
static unsigned char far *s_psave = 0;
static int s_lastPct = -1;

void gen_progress_begin( const char *title ) {
  s_px = ( ( 640 - s_pw ) / 2 ) & ~1; s_py = 70;
  s_lastPct = -1;
  s_psave = ui_save( s_px, s_py, s_pw + 6, s_ph + 3 );
  ui_window( s_px, s_py, s_pw, s_ph, title, 1 );
}

void gen_progress_set( int pct, const char *text ) {
  gui_mouse_hide( );
  vid_fill( s_px + 6, s_py + 15, s_pw - 12, 10, LGRAY );
  ui_text_fit( s_px + 10, s_py + 16, s_pw - 20, text, BLACK, -1 );
  if ( pct >= 0 ) {
    int bw = s_pw - 24;
    if ( pct != s_lastPct ) {
      ui_sunken( s_px + 10, s_py + 30, bw + 4, 12, WHITE );
      vid_fill( s_px + 12, s_py + 31, bw * pct / 100, 10, BLUE );
      s_lastPct = pct;
    }
  }
  gui_mouse_show( );
}

void gen_progress_end( void ) {
  if ( s_psave ) ui_restore( s_px, s_py, s_pw + 6, s_ph + 3, s_psave );
  s_psave = 0;
}

void gen_status_text( const GenJob *j, char *out ) {
  if ( !strncmp( j->text, "inventing", 9 ) ) strcpy( out, "Inventing a random picture..." );
  else if ( !strncmp( j->text, "waiting", 7 ) ) strcpy( out, "Waiting for MindServer (another picture is being drawn)..." );
  else sprintf( out, "Drawing: %s  (%d%%)", j->text, j->pct );
}

// ---------------------------------------------------------------- jobs

int gen_submit( GenJob *j, const char *prompt, const char *title, int random ) {
  char path[200], enc[130], buf[130];
  memset( j, 0, sizeof( *j ) );
  url_encode( enc, sizeof( enc ), title ? title : "" );
  sprintf( path, "/gen?mode=%s%s%s%s", cfg_cga ? "cga" : "640", random ? "&random=1" : "",
           enc[0] ? "&title=" : "", enc );
  int rc = random ? http_open( cfg.server, cfg.port, "POST", path, 0, 0, 0 )
                  : http_open( cfg.server, cfg.port, "POST", path, prompt, (unsigned)strlen( prompt ), "text/plain" );
  if ( rc ) { str_copy( j->err, net_error( ), sizeof( j->err ) ); return 1; }
  int st;
  while ( ( st = http_headers( ) ) == NET_AGAIN ) ;
  int got = 0;
  while ( st > 0 && got < (int)sizeof( buf ) - 1 ) {          // the body, also for an error answer
    int r = http_read( buf + got, sizeof( buf ) - 1 - got );
    if ( r > 0 ) got += r; else if ( r != NET_AGAIN ) break;
  }
  http_close( );
  buf[got] = 0;
  char *nl = strchr( buf, '\n' );
  if ( nl ) *nl = 0;
  if ( st == 200 && buf[0] == 'J' ) { j->n = atoi( buf + 2 ); return 0; }
  if ( st > 0 && buf[0] == 'E' && buf[1] ) str_copy( j->err, buf + 2, sizeof( j->err ) );
  else str_copy( j->err, st > 0 ? "MindServer did not accept the job." : net_error( ), sizeof( j->err ) );
  return 1;
}

// Abort, not http_close: mTCP's close() waits for MindServer to close its side, and a job stream
// stays open until the job ends, so Esc would wait for the picture (and a cancel come too late).
static void close_stream( GenJob *j ) {
  if ( j->open ) { http_abort( ); net_timeout_ms = j->saveTimeout; }
  j->open = j->hdr = 0;
}

// A dropped stream: try again (the job goes on on MindServer, and its result comes again)
static int dropped( GenJob *j, const char *why ) {
  close_stream( j );
  if ( ++j->tries > GEN_TRIES ) {
    sprintf( j->err, "Lost the connection to MindServer (%s).", why );
    return GEN_FAIL;
  }
  return GEN_AGAIN;
}

int gen_poll( GenJob *j, char *prompt, unsigned psize ) {
  if ( !j->open ) {
    char path[32];
    sprintf( path, "/job/%d?wait=1", j->n );
    if ( http_open( cfg.server, cfg.port, "GET", path, 0, 0, 0 ) ) return dropped( j, net_error( ) );
    j->open = 1; j->hdr = 0;
    j->saveTimeout = net_timeout_ms;
    net_timeout_ms = 60000ul;          // MindServer sends a status line at least every 5 s
  }
  if ( !j->hdr ) {
    int st = http_headers( );
    if ( st == NET_AGAIN ) return GEN_AGAIN;
    if ( st != 200 ) {
      if ( st > 0 ) {                  // MindServer answered: final (404 = it restarted, the job is gone)
        close_stream( j );
        strcpy( j->err, st == 404 ? "MindServer no longer has this job (was it restarted?)." : "MindServer refused the job." );
        return GEN_FAIL;
      }
      return dropped( j, net_error( ) );
    }
    j->hdr = 1;
  }
  char line[ 1100 ];                   // a P line holds the whole prompt; on the stack (DGROUP is full)
  int r = http_line( line, sizeof( line ) );
  if ( r == NET_AGAIN ) return GEN_AGAIN;
  if ( r != 1 ) return dropped( j, r == NET_DONE ? "the stream ended" : net_error( ) );
  switch ( line[0] ) {
    case 'S': {
      j->pct = 0; j->text[0] = 0;
      sscanf( line + 2, "%*s %d %59[^\n]", &j->pct, j->text );
      return GEN_STATUS;
    }
    case 'P':
      if ( prompt ) str_copy( prompt, line + 2, psize );
      return GEN_PROMPT;
    case 'I':
      str_copy( j->id, line + 2, sizeof( j->id ) );
      str_copy( j->title, strlen( line ) > 11 ? line + 11 : "", sizeof( j->title ) );
      close_stream( j );
      return GEN_DONE;
    case 'E':
      str_copy( j->err, line[1] ? line + 2 : "The picture failed.", sizeof( j->err ) );
      close_stream( j );
      return GEN_FAIL;
    case 'D':
      return dropped( j, "no result" );
  }
  return GEN_AGAIN;
}

void gen_stop( GenJob *j ) { close_stream( j ); }

void gen_cancel( GenJob *j ) {
  close_stream( j );
  if ( j->n > 0 ) {
    char path[32];
    sprintf( path, "/job/%d/cancel", j->n );
    app_post_short( path, 0 );
  }
}
