// DeskMind - picture jobs on MindServer (Create, Create > Random, Pictures > Auto generation).
//
// POST /gen[?random=1] -> 'J <n>', then GET /job/<n>?wait=1 streams lines:
//   S <state> <pct> <text>    progress (also a heartbeat every 5 s)
//   P <prompt>                a random job's prompt (latentexplore), once
//   I <id> <title>            done
//   E <message>               failed (also "Cancelled")
//   D                         end of the stream
// gen_poll never blocks for long, so a slideshow can keep showing while the next picture is drawn.
// It holds the one mTCP socket while following: close it (gen_stop) before any other request.

#ifndef DM_GEN_H
#define DM_GEN_H

struct GenJob {
  int n;                      // MindServer job number
  int open, hdr;              // following the stream / its headers are read
  int tries;                  // reconnects so far
  int pct;
  unsigned long saveTimeout;  // net_timeout_ms while not following
  char text[60];              // status text from the last S line
  char id[9];
  char title[40];
  char err[120];              // why it failed (GEN_FAIL / gen_submit)
};

enum { GEN_AGAIN, GEN_STATUS, GEN_PROMPT, GEN_DONE, GEN_FAIL };

// POST /gen (random = 1: no prompt, latentexplore invents it).  0 = ok, else j->err says why.
int  gen_submit( GenJob *j, const char *prompt, const char *title, int random );
// Follows the job: GEN_AGAIN (nothing new), GEN_STATUS (j->pct/text), GEN_PROMPT (copied into
// prompt), GEN_DONE (j->id/title, stream closed) or GEN_FAIL (j->err, stream closed).
// A dropped stream is reopened (up to 3 times): MindServer sends the result again.
int  gen_poll( GenJob *j, char *prompt, unsigned psize );
void gen_stop( GenJob *j );       // stop following (MindServer finishes the job)
void gen_cancel( GenJob *j );     // stop following and POST /job/<n>/cancel

// The progress box of the Create screen (one at a time)
void gen_progress_begin( const char *title );
void gen_progress_set( int pct, const char *text );     // pct < 0: text only
void gen_progress_end( void );
// "Drawing: step 3/8  (40%)" or "Inventing a random picture..." from a job's status
void gen_status_text( const GenJob *j, char *out );     // out: 120 chars

#endif
