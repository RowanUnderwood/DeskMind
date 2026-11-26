// DeskMind - Pictures > Auto generation: N random pictures (latentexplore invents each prompt on
// the PC, Krea 2 draws it), shown as a slideshow while the next one is drawn.
//
// The first picture is followed in the Create progress box.  Then the slideshow starts: each
// picture stays up for at least the slideshow delay, and the next one switches in with the
// slideshow effect as soon as it has been downloaded.  Only one job runs at a time, and its
// stream is closed before the picture is downloaded (mTCP has one socket).  Esc (or a click)
// cancels the pending job on MindServer and ends the show.  Pictures go into the Gallery.

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "app.h"
#include "scr.h"
#include "gen.h"
#include "slide.h"
#include "jukebox.h"
#include "video.h"
#include "sound.h"
#include "sys.h"
#include "cfg.h"

#define AUTO_MAX  50

// The show, once the first picture is there.  Returns the number of pictures shown; *err gets why
// it stopped early ("" = it finished or Esc), *cancelled = 1 after Esc / a click.
static int show( GenJob *j, const char *firstId, int total, char *err, int *cancelled ) {
  unsigned char far *buf = slide_buf_begin( );
  if ( !buf ) {
    sprintf( err, "Not enough memory for the slideshow (%s). A picture needs 63K or EMS.", slide_fail_note( ) );
    return 0;
  }
  int music = jb_slides_begin( );
  char path[80], title[40];
  unsigned long delay = (unsigned long)( cfg.slide_delay > 0 ? cfg.slide_delay : 8 ) * 182ul / 10ul;

  app_pic_path( path, firstId );
  int shown = 0;
  if ( slide_show_file( path, buf, cfg.slide_effect, title, sizeof( title ) ) == 0 ) shown = 1;
  else { strcpy( err, "The first picture could not be read." ); total = 0; }
  if ( shown ) slide_title( title, 1, total, "" );
  int titleOn = shown, ready = 0, pending = 0, paused = 0, skip = 0, quit = 0, lastPct = -1;
  char nextId[9] = "";
  unsigned long t0 = ticks( );

  if ( shown < total ) {
    if ( gen_submit( j, 0, 0, 1 ) ) str_copy( err, j->err, 120 );
    else pending = 1;
  }

  while ( !quit ) {
    jb_poll( );
    unsigned long el = ticks( ) - t0;
    int enough = !paused && ( el >= delay || skip );
    if ( titleOn && el > 55 ) { slide_repair( path ); titleOn = 0; }   // ~3 s, then repair the strip

    // Follow the next picture
    if ( pending && !ready ) {
      int r = gen_poll( j, 0, 0 );
      if ( r == GEN_DONE ) {
        if ( app_download_pic_q( j->id, 1 ) ) { strcpy( err, "A picture was made but could not be downloaded (Gallery Sync gets it)." ); pending = 0; }
        else { strcpy( nextId, j->id ); ready = 1; }
      }
      else if ( r == GEN_FAIL ) { str_copy( err, j->err, 120 ); pending = 0; }
      else if ( r == GEN_STATUS && enough && !titleOn && j->pct != lastPct ) {
        // The delay is over and the next one isn't ready: say how far it is
        char ex[24];
        if ( !strncmp( j->text, "inventing", 9 ) ) strcpy( ex, "next: inventing  " );
        else sprintf( ex, "next: %d%%  ", j->pct );
        slide_title( title, shown, total, ex );
        lastPct = j->pct;
      }
    }

    int k = slide_input( );
    if ( k == K_ESC || k == 1 || k == 'q' || k == 'Q' ) { quit = 1; *cancelled = 1; break; }
    if ( k == ' ' || k == K_ENTER || k == K_RIGHT ) { skip = 1; paused = 0; }
    else if ( k == 'p' || k == 'P' ) {
      paused = !paused;
      slide_title( title, shown, total, paused ? "PAUSED  " : "" );
      titleOn = 1; t0 = ticks( );                 // the delay starts again after a pause
    }
    if ( !enough ) continue;

    if ( ready ) {                                  // switch to the next picture
      app_pic_path( path, nextId );
      if ( slide_show_file( path, buf, cfg.slide_effect, title, sizeof( title ) ) == 0 ) {
        shown++;
        slide_title( title, shown, total, "" );
        titleOn = 1;
      }
      ready = 0; skip = 0; lastPct = -1;
      t0 = ticks( );
      pending = 0;
      if ( shown < total && !err[0] ) {
        if ( gen_submit( j, 0, 0, 1 ) ) str_copy( err, j->err, 120 );
        else pending = 1;
      }
    }
    else if ( !pending ) break;                    // the last one (or an error) has had its time
  }
  if ( pending && !ready ) gen_cancel( j );       // Esc: nothing more is drawn
  slide_buf_end( );
  jb_slides_end( music );
  return shown;
}

void autogen_run( void ) {
  if ( !app_need_net( "Auto generation" ) ) return;
  static char num[4] = "5";
  if ( !input_box( "Auto generation", "How many random pictures? (1-50)", num, sizeof( num ) ) ) return;
  int total = atoi( num );
  if ( total < 1 || total > AUTO_MAX ) { msg_box( "Auto generation", "Type a number from 1 to 50.", "OK" ); return; }

  GenJob j;
  char t[120], err[120] = "";
  gen_progress_begin( "Auto generation" );
  gen_progress_set( 0, "Asking latentexplore for an idea..." );
  if ( gen_submit( &j, 0, 0, 1 ) ) { gen_progress_end( ); msg_box( "Auto generation", j.err, "OK" ); return; }
  int r;
  for ( ;; ) {                                     // the first picture, in the progress box
    r = gen_poll( &j, 0, 0 );
    if ( r == GEN_AGAIN ) {
      if ( kbd_get( ) == K_ESC ) {
        gen_cancel( &j );
        gen_progress_end( );
        app_status( "Auto generation cancelled." );
        return;
      }
      continue;
    }
    if ( r == GEN_STATUS ) { gen_status_text( &j, t ); gen_progress_set( j.pct, t ); continue; }
    if ( r == GEN_PROMPT ) continue;
    break;
  }
  if ( r == GEN_FAIL ) { gen_progress_end( ); msg_box( "Auto generation", j.err, "OK" ); return; }
  gen_progress_set( 100, "Downloading the picture..." );
  int rc = app_download_pic( j.id );
  gen_progress_end( );
  if ( rc ) { msg_box( "Auto generation", "The picture was made but could not be downloaded. Try Sync in the Gallery.", "OK" ); return; }

  char first[9];
  strcpy( first, j.id );
  int cancelled = 0;
  gui_mouse_hide( );
  int shown = show( &j, first, total, err, &cancelled );
  app_gui_mode( );
  gui_mouse_show( );
  gallery_rescan( );
  app_redraw( );
  if ( err[0] && !cancelled ) msg_box( "Auto generation", err, "OK" );
  app_status( "Auto generation: %d of %d picture%s shown%s", shown, total, total == 1 ? "" : "s",
              cancelled ? " (stopped with Esc)." : ". They are in the Gallery." );
}
