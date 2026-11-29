#!/usr/bin/env python3
"""Drives a throwaway interactive zsh with your Homebrew plugins + zsh-histlist,
sends keystrokes, and logs the line editor's state. Doesn't touch ~/.zshrc or
your real history. Results go to results.txt next to this script."""
import os, pty, sys, time, select, fcntl, termios, struct, tempfile, shutil, subprocess

HERE   = os.path.dirname(os.path.abspath(__file__))
PLUGIN = os.path.abspath(os.path.join(HERE, '..', 'zsh-histlist.plugin.zsh'))
LOG    = os.path.join(HERE, 'results.txt')
RAWDIR = os.path.join(HERE, 'raw'); os.makedirs(RAWDIR, exist_ok=True)
BREW   = '/opt/homebrew/share'

HISTORY = [
    'echo alpha one', 'git status', 'git commit -m "fix typo"', 'ls -la',
    'echo GIT is great', 'docker ps', 'git push', 'echo alpha two',
    'git log --oneline', 'git status --short',
    'echo long ' + 'abcdefghij' * 15,
] + [f'printf "scroll %02d\\n"' % n for n in range(1, 13)]

ZSHRC = r'''
PS1='HTP> '
HISTFILE=$ZDOTDIR/hist; HISTSIZE=1000; SAVEHIST=1000
setopt EXTENDED_HISTORY HIST_IGNORE_ALL_DUPS HIST_FIND_NO_DUPS SHARE_HISTORY
ZSH_AUTOSUGGEST_IGNORE_WIDGETS+=( _ht_dump )
source BREW/zsh-autosuggestions/zsh-autosuggestions.zsh
source BREW/zsh-history-substring-search/zsh-history-substring-search.zsh
HISTORY_SUBSTRING_SEARCH_PREFIXED=true
HISTORY_SUBSTRING_SEARCH_HIGHLIGHT_FOUND=''
HISTORY_SUBSTRING_SEARCH_HIGHLIGHT_NOT_FOUND=''
source PLUGIN
source BREW/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
# --- the user's own arrow bindings, as in their .zshrc ---
bindkey '^[[A' history-substring-search-up
bindkey '^[[B' history-substring-search-down
bindkey '^[OA' history-substring-search-up
bindkey '^[OB' history-substring-search-down
[[ -n "$terminfo[kcuu1]" ]] && bindkey "$terminfo[kcuu1]" history-substring-search-up
[[ -n "$terminfo[kcud1]" ]] && bindkey "$terminfo[kcud1]" history-substring-search-down
autoload -Uz compinit && compinit -u -d $ZDOTDIR/.zcompdump
[[ -f ~/.fzf.zsh && -n $HT_FZF ]] && source ~/.fzf.zsh
typeset -gi _ht_n=0
_ht_dump() {
  (( ++_ht_n ))
  {
    print -r -- "  [dump $_ht_n] LASTWIDGET=$LASTWIDGET  sel=$_histlist_sel  KEYTIMEOUT=$KEYTIMEOUT  esc-key=$(bindkey '^[')"
    print -r -- "    BUFFER=${(qq)BUFFER}  CURSOR=$CURSOR"
    print -r -- "    POSTDISPLAY=${(qqqq)POSTDISPLAY}"
    print -r -- "    items=(${(j: | :)_histlist_items})"
    print -rl -- "    hl: "${^region_highlight}
  } >> $HT_LOG
}
zle -N _ht_dump
bindkey '^Xd' _ht_dump
if [[ -n $HT_TRACE ]]; then
  functions[_ht_upd]=$functions[_histlist_update]
  _histlist_update() {
    print -r -- "    . update WIDGET=$WIDGET LASTWIDGET=$LASTWIDGET BUFFER=${(qq)BUFFER} comp=$_histlist_comp" >> $HT_LOG
    _ht_upd "$@"
  }
fi
_ht_status() { print -r -- "  [run log]"; sed 's/^/    /' $HISTLIST_LOG 2>&1 } >> $HT_LOG
cd $ZDOTDIR/files
'''.replace('BREW', BREW).replace('PLUGIN', PLUGIN)

K = dict(UP='\x1b[A', DOWN='\x1b[B', RIGHT='\x1b[C', LEFT='\x1b[D', TAB='\t', BS='\x7f',
         ENTER='\r', CTRLC='\x03', DUMP='\x18d', CTRLU='\x15', ESC='\x1b')

SCENARIOS = [
    ('type "git"',                        ['git', 'DUMP']),
    ('type "gitx" then backspace',        ['gitx', 'DUMP', 'BS', 'DUMP']),
    ('backspace down to 1 char',          ['gi', 'BS', 'DUMP']),
    ('select with down/up',               ['git', 'DOWN', 'DUMP', 'DOWN', 'DUMP', 'UP', 'UP', 'DUMP', 'UP', 'DUMP']),
    ('select then keep typing',           ['git', 'DOWN', ' x', 'DUMP']),
    ('up on empty prompt walks history',  ['UP', 'SNAP', 'DUMP', 'UP', 'SNAP', 'DUMP', 'DOWN', 'SNAP', 'DUMP',
                                           'BS', 'SNAP', 'DUMP', 'UP', 'SNAP', 'DUMP']),
    ('accept ghost text with right',      ['git st', 'DUMP', 'RIGHT', 'DUMP']),
    ('tab completion hides list',         ['echo al', 'DUMP', 'TAB', 'DUMP', 'TAB', 'DUMP', 'x', 'DUMP']),
    ('select + enter runs it',            ['echo alp', 'DOWN', 'ENTER', 'WAIT', 'DUMP', '_ht_status', 'ENTER', 'WAIT']),
    ('enter fills the line when HISTLIST_ENTER_RUNS=0', ['HISTLIST_ENTER_RUNS=0', 'ENTER', 'WAIT',
                                           'echo alp', 'DOWN', 'ENTER', 'DUMP', 'ENTER', 'WAIT', 'DUMP']),
    ('select + right fills the line',     ['git', 'DOWN', 'RIGHT', 'DUMP', ' x', 'DUMP']),
    ('select, left, right only moves cursor', ['git', 'DOWN', 'LEFT', 'LEFT', 'RIGHT', 'DUMP', 'RIGHT', 'DUMP', 'RIGHT', 'DUMP']),
    ('select + tab fills the line',       ['git', 'DOWN', 'TAB', 'DUMP', ' x', 'DUMP']),
    ('tab completion: cycle + screen',    ['echo al', 'SNAP', 'TAB', 'SNAP', 'DUMP', 'TAB', 'SNAP', 'DUMP',
                                           'TAB', 'SNAP', 'DUMP', 'TAB', 'SNAP', 'DUMP', 'x', 'SNAP', 'DUMP']),
    ('tab opens menu while list is shown', ['echo alpha', 'SNAP', 'TAB', 'SNAP', 'DUMP', 'TAB', 'SNAP', 'DUMP',
                                           'TAB', 'SNAP', 'DUMP', 'x', 'SNAP', 'DUMP', 'BS', 'BS', 'SNAP', 'DUMP']),
    ('menu select mode',                  ['zstyle ":completion:*" menu select', 'ENTER', 'WAIT',
                                           'echo alpha', 'TAB', 'SNAP', 'DUMP', 'TAB', 'SNAP', 'DUMP',
                                           'TAB', 'SNAP', 'DUMP', 'ENTER', 'SNAP', 'DUMP', 'x', 'SNAP', 'DUMP']),
    ('esc timing',                        ['git', 'ESCTIME', 'CTRLU',
                                           'HISTLIST_KEYTIMEOUT=100', 'ENTER', 'WAIT', 'git', 'ESCTIME', 'CTRLU',
                                           'HISTLIST_KEYTIMEOUT=1', 'ENTER', 'WAIT', 'git', 'ESCTIME', 'DUMP', 'CTRLU']),
    ('esc closes list and drops selection', ['git', 'DOWN', 'DOWN', 'ESC', 'DUMP', 'UP', 'DUMP', 'CTRLU', 'git', 'ESC', 'DUMP', 'x', 'DUMP']),
    ('ctrl-c clears and plugin still works', ['git', 'CTRLC', 'WAIT', 'DUMP', 'git', 'DUMP', 'CTRLC', 'WAIT', 'DUMP']),
    ('success-only',                      ['ls /nonexistent-histlist', 'ENTER', 'WAIT',
                                           'echo okcmd', 'ENTER', 'WAIT',
                                           'false', 'ENTER', 'WAIT',
                                           'nonexist', 'DUMP', 'CTRLU',
                                           'okc', 'DUMP', 'CTRLU',
                                           'fals', 'DUMP', 'CTRLU',
                                           '_ht_status', 'ENTER', 'WAIT']),
    ('frequency ranking',                 ['echo freq', 'ENTER', 'WAIT', 'echo freq', 'ENTER', 'WAIT',
                                           'echo freq', 'ENTER', 'WAIT', 'echo rare', 'ENTER', 'WAIT',
                                           'echo ', 'DUMP', 'CTRLU',
                                           'HISTLIST_RANK_FREQUENCY=0', 'ENTER', 'WAIT',
                                           'echo ', 'DUMP']),
    ('long entries are shortened',        ['long', 'DUMP', 'DOWN', 'DUMP']),
    ('scroll through 12 results',         ['scroll', 'SNAP', 'DUMP'] + ['DOWN'] * 9 + ['SNAP', 'DUMP', 'DOWN', 'DOWN', 'DOWN', 'DOWN', 'SNAP', 'DUMP', 'UP', 'SNAP', 'DUMP']),
    ('select + tab, then tab completes again', ['echo al', 'DOWN', 'TAB', 'DUMP', 'CTRLU', 'echo al', 'TAB', 'TAB', 'TAB', 'SNAP', 'DUMP']),
    ('timestamps + selected row',         ['git', 'SNAP', 'DUMP', 'DOWN', 'DOWN', 'SNAP', 'DUMP']),
    ('enter leaves no ghost text behind', ['cd /tmp', 'ENTER', 'WAIT', 'cd', 'SNAP', 'ENTER', 'WAIT', 'SNAP']),
    ('bindings after first prompt',       ['for k in "^[[A" "^[OA" "^[[B" "^[OB" "^[[C" "^[OC" "^I" "^M"; do bindkey $k; done >> $HT_LOG; print -r -- "tab->$_histlist_tab_orig enter->$_histlist_enter_orig fzf_default_completion->$fzf_default_completion" >> $HT_LOG', 'ENTER', 'WAIT']),
]
TRACE = set()

def log(s):
    with open(LOG, 'a') as f: f.write(s + '\n')

def run(i, name, steps, zd, env):
    pid, fd = pty.fork()
    if pid == 0:
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack('HHHH', 30, 100, 0, 0))
        os.execve('/bin/zsh', ['zsh', '-i'], env)
    out = bytearray()
    def pump(t, until_prompts=None):
        end = time.time() + t
        while time.time() < end:
            if until_prompts is not None and out.count(b'HTP> ') >= until_prompts:
                pump(0.3); return True
            r, _, _ = select.select([fd], [], [], 0.05)
            if r:
                try: out.extend(os.read(fd, 65536))
                except OSError: return False
        return until_prompts is None
    def send(b):
        try: os.write(fd, b); return True
        except OSError:
            log('  !! zsh exited early'); return False
    if not pump(15, until_prompts=1):
        log('  !! no prompt within 15s')
    prompts = 1
    snaps = []
    for s in steps:
        if s == 'SNAP':
            pump(0.3); snaps.append(len(out)); continue
        if s == 'ESCTIME':
            pump(0.5); before = len(out); t0 = time.time()
            send(b'\x1b')
            while time.time() - t0 < 3:
                r, _, _ = select.select([fd], [], [], 0.002)
                if r:
                    try: out.extend(os.read(fd, 65536))
                    except OSError: break
                    if len(out) > before: break
            log(f'  esc -> redraw: {int((time.time() - t0) * 1000)} ms   (KEYTIMEOUT inside zsh logged below)')
            pump(0.3); continue
        if s == 'WAIT':
            prompts += 1
            if not pump(10, until_prompts=prompts): log('  !! timed out waiting for prompt')
            continue
        if not send(K.get(s, s).encode()): break
        pump(0.9 if s == 'ESC' else 0.4)   # Esc alone needs KEYTIMEOUT to pass
    send(b'\x03'); pump(0.3); send(b'exit\r'); pump(0.6)
    try: os.kill(pid, 9)
    except ProcessLookupError: pass
    os.waitpid(pid, 0)
    with open(os.path.join(RAWDIR, f'{i:02d}.txt'), 'wb') as f: f.write(bytes(out))
    with open(os.path.join(RAWDIR, f'{i:02d}.snaps'), 'w') as f: f.write(' '.join(map(str, snaps)))
    import re
    for m in set(re.findall(rb'[\w-]+:\d+: [^\r\n]{0,80}', bytes(out))):
        log('  !! shell error: ' + m.decode(errors='replace'))

def main():
    if os.path.exists(LOG): os.remove(LOG)
    log('zsh: ' + subprocess.run(['/bin/zsh', '--version'], capture_output=True, text=True).stdout.strip())
    try:
        log('brew: ' + subprocess.run(['brew', 'list', '--versions', 'zsh-autosuggestions',
            'zsh-history-substring-search', 'zsh-syntax-highlighting', 'fzf'],
            capture_output=True, text=True).stdout.replace('\n', '; '))
    except Exception as e: log(f'brew: {e}')
    for i, (name, steps) in enumerate(SCENARIOS, 1):
        zd = tempfile.mkdtemp(prefix='histlist-')
        os.makedirs(os.path.join(zd, 'files'))
        for fn in ('alpha1', 'alpha2', 'alpha3', 'beta'): open(os.path.join(zd, 'files', fn), 'w').close()
        with open(os.path.join(zd, '.zshrc'), 'w') as f: f.write(ZSHRC)
        with open(os.path.join(zd, 'hist'), 'w') as f:
            for n, c in enumerate(HISTORY): f.write(f': {1700000000 + n}:0;{c}\n')
        env = dict(os.environ, ZDOTDIR=zd, HT_LOG=LOG, TERM='xterm-256color')
        env['XDG_DATA_HOME'] = zd
        env.pop('HT_TRACE', None)
        if name in TRACE: env['HT_TRACE'] = '1'
        env['HT_FZF'] = '1'                       # mirror the real setup (fzf binds Tab)
        log(f'\n=== {i:02d}. {name}  keys: {steps}')
        run(i, name, steps, zd, env)
        shutil.rmtree(zd, ignore_errors=True)
    print(f'Done. Results in {LOG}')

main()
