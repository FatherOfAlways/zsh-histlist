<div align="center">
  <img src="assets/icon-dark.svg" alt="zsh-histlist icon" width="128">
  <h1>zsh-histlist</h1>
  <p>A PSReadLine-style history list for zsh, like PowerShell's `ListView` predictions. As you type, a list of past commands that contain what you've typed appears under the prompt. The matching part is highlighted, and you can select an entry with the arrow keys.</p>
</div>

```zsh
❯ brew in
   brew info arq                                                         2026-11-21 14:02
 > brew install --cask ghostty                                           2026-11-18 09:47
   brew install fzf                                                      2026-11-02 18:30
   [2/14]
```

## Disclaimer

> [!WARNING]  
> If you come across this project, please be advised that it was entirely vibecoded for my own personal use. I do not offer support for it nor take responsibility for any damage that might be incurred by its use. Thank you. 

## Features

- **Substring matching:** finds history entries that contain what you typed anywhere, not only at the start. Matching ignores case.
- **Highlighting:** every occurrence of what you typed is highlighted in each row.
- **Keyboard selection:** ↑/↓ move through the list, and the selected command goes on the line. Enter runs it, → or Tab keeps it on the line so you can edit it first, and Esc goes back to what you typed.
- **Scrolling:** up to 100 results, 8 visible at a time, with a `[n/total]` counter below the list.
- **Timestamps:** when each command was last run, right-aligned on its row.
- **Successful commands only:** commands whose last run failed (typos, wrong paths, …) are left out.
- **Frequency ranking:** commands you run often and recently come first. A run's weight fades over time.
- **Works alongside:** *zsh-autosuggestions*, *zsh-history-substring-search*, *zsh-syntax-highlighting*, *fzf's* Tab completion and *zsh's* completion menu (including `menu select`).

## Requirements

- **zsh 5.9 or newer.** macOS ships 5.9, and so does Ubuntu 24.04. Check with `zsh --version`.
- **`EXTENDED_HISTORY` set**, for timestamps: `setopt EXTENDED_HISTORY`.
- No external tools.

## Installation

1. Clone the repository:

   ```sh
   git clone https://github.com/FatherOfAlways/zsh-histlist.git ~/.zsh/plugins/zsh-histlist
   ```

2. Source it in `~/.zshrc`. Load order matters for two plugins:

   - **zsh-autosuggestions** must be sourced **before** zsh-histlist, because the plugin wraps some of its functions when it loads.
   - **zsh-syntax-highlighting** should come **after** zsh-histlist, as its README asks for every plugin that defines widgets.

   zsh-history-substring-search can go anywhere, for example after zsh-syntax-highlighting as its own README suggests. The plugin looks for it when you press ↑/↓, not when it loads.

   ```zsh
   source /opt/homebrew/share/zsh-autosuggestions/zsh-autosuggestions.zsh
   source ~/.zsh/plugins/zsh-histlist/zsh-histlist.plugin.zsh
   source /opt/homebrew/share/zsh-syntax-highlighting/zsh-syntax-highlighting.zsh
   source /opt/homebrew/share/zsh-history-substring-search/zsh-history-substring-search.zsh
   ```

3. Open a new terminal window.

Any settings (see [Configuration](#configuration)) go before the `source` line.

### `bindkey` lines in your `.zshrc`

The plugin binds ↑, ↓, →, Tab, Enter and Esc. Plugins and `.zshrc` lines that run later can bind those keys again, for example `bindkey '^[[A' history-substring-search-up` or fzf binding Tab. So the plugin checks the bindings again at the first prompt, as follows:

- **↑ / ↓:** taken over if they're bound to a history widget (history-substring-search, `up-line-or-history`, …). Any other custom binding is left alone.
- **Tab / Enter:** whatever they were bound to (for example `fzf-completion`) is remembered, and it still runs whenever the list isn't involved.
- **→:** taken over only if it's bound to `forward-char` (the default). It still moves the cursor and accepts zsh-autosuggestions' ghost text whenever no row is selected.
- **Esc:** taken only if nothing else uses it on its own, so vi mode is left alone.

## Usage

| Key | List shown, nothing selected | Row selected | No list |
|---|---|---|---|
| **↓** | Select the first row | Next row (the view scrolls). Past the last row, back to what you typed | Walk history (history-substring-search) |
| **↑** | Select the last row | Previous row. Above the first row, back to what you typed | Walk history (history-substring-search) |
| **→** | Move the cursor / accept the ghost text | With the cursor at the end: keep the selected command on the line and close the list. Otherwise: move the cursor | Move the cursor / accept the ghost text |
| **Tab** | Normal completion. The list hides while completion's menu is open | Keep the selected command on the line and close the list | Normal completion |
| **Enter** | Run the line | Run the selected command (see `HISTLIST_ENTER_RUNS`) | Run the line |
| **Esc** | Close the list | Close the list and go back to what you typed | Nothing |
| **Ctrl-C** | Cancel the line and clear the list | Cancel the line and clear the list | Cancel the line |

The list only opens when you edit the line: typing, deleting, pasting, undo, and so on. Until then it stays closed:

- at a new prompt
- while you walk history with ↑/↓ (a recalled command doesn't open the list)
- after →, Tab or Esc on the list
- after completion (completion moving through its own menu doesn't count as an edit)

When ↑/↓ walk history and the recalled command spans several lines, they first move the cursor between its lines, and only go on to the next history entry from the first (↑) or last (↓) line. That's history-substring-search's normal behaviour, and the plugin leaves the cursor where it puts it.

Selecting a row replaces the line with that command. The list keeps showing results for what you originally typed until you edit the line yourself.

### Which entries are listed

1. **Matching:** history entries that contain what you typed, ignoring case. An entry identical to what you typed is skipped, and so are multi-line commands.
2. **Filtering:** only commands whose most recent run succeeded, if `HISTLIST_SUCCESS_ONLY=1`.
3. **Ordering:** by frequency and recency (`HISTLIST_RANK_FREQUENCY=1`), or simply newest first.
4. **Limits:** up to `HISTLIST_MAX_RESULTS` results, `HISTLIST_MAX` of them visible at a time.

## Configuration

Set any of these **before** the `source` line in `~/.zshrc`.

### List and layout

| Setting | Default | Description |
|---|---|---|
| `HISTLIST_MAX` | `8` | Rows visible at once |
| `HISTLIST_MAX_RESULTS` | `100` | How many results you can scroll through |
| `HISTLIST_MIN` | `1` | Characters to type before the list appears |
| `HISTLIST_WIDTH` | `75` | Maximum width of the command text, in % of the terminal width. Longer commands end in `...` (selecting one still uses the full command). |
| `HISTLIST_COUNTER` | `auto` | `[n/total]` line below the list: `auto` (only when there are more results than rows), `always` or `never` |
| `HISTLIST_SHOW_TIME` | `1` | Show when each command was last run (`0` = off) |
| `HISTLIST_TIME_FORMAT` | `'%Y-%m-%d %H:%M'` | Timestamp format (`strftime`, see `man strftime`) |

On a very narrow terminal the timestamps are left out so the commands still fit.

### Colours and styles

Styles use zsh's highlight syntax: `fg=…`, `bg=…`, `bold`, `underline`, `standout`, combined with commas. Colours can be names (`yellow`, `cyan`, `default`) or numbers from 0 to 255. On a dark terminal, `bg=233` to `bg=240` are greys from darkest to lightest.

| Setting | Default | Description |
|---|---|---|
| `HISTLIST_STYLE` | `'fg=8'` | List rows (dimmed) |
| `HISTLIST_MATCH_STYLE` | `'fg=yellow,bold'` | The part you typed, and the `>` marker |
| `HISTLIST_SELECTED_STYLE` | `'fg=default,bg=236'` | The selected row, across the full width. `''` = no row highlight, only the `>` marks it |
| `HISTLIST_TIME_STYLE` | `'fg=8'` | Timestamps (on the selected row, the time uses the selected style) |
| `HISTLIST_COUNTER_STYLE` | `'fg=cyan'` | The `[n/total]` counter |

### Keys

| Setting | Default | Description |
|---|---|---|
| `HISTLIST_ENTER_RUNS` | `1` | Enter on a selected row: `1` = run it straight away, `0` = keep it on the line and close the list (like → and Tab) |
| `HISTLIST_KEYTIMEOUT` | `10` | How long zsh waits after Esc, in 1/100 s (zsh's own default is `40`). `''` = leave `KEYTIMEOUT` alone. See [Esc and KEYTIMEOUT](#esc-and-keytimeout). |

### Successful commands only

| Setting | Default | Description |
|---|---|---|
| `HISTLIST_SUCCESS_ONLY` | `1` | Only list commands whose last run succeeded |
| `HISTLIST_OK_STATUS` | `( 0 130 )` | Exit statuses that count as success. `130` means stopped with Ctrl-C, so `tail -f`, `ping` and the like stay listed. This is an array: `HISTLIST_OK_STATUS=( 0 130 141 )`. |
| `HISTLIST_SHOW_UNKNOWN` | `1` | Commands with no recorded result, such as ones from before the plugin was installed: `1` = list them, `0` = hide them until they've succeeded once |

What counts is the command's **most recent** run: a command that failed once and later succeeded is listed again. Any exit status not in `HISTLIST_OK_STATUS` counts as a failure. That includes commands that exit 1 in normal use, such as `grep` with no matches or `diff` with differences.

### Frequency ranking

| Setting | Default | Description |
|---|---|---|
| `HISTLIST_RANK_FREQUENCY` | `1` | `1` = rank by how often and how recently you ran a command, `0` = newest first |
| `HISTLIST_RANK_HALFLIFE` | `50` | A run's weight halves every this many commands |
| `HISTLIST_RANK_POOL` | `300` | How many of the most recent matches are considered when ranking (for speed) |

Each run of a command adds to its score, and newer runs count more. With the default half-life, a command you ran 50 commands ago counts half as much as one you just ran. So something you use daily beats a one-off from five minutes ago, but old habits fade. Ties fall back to newest first.

Your zsh history keeps only the latest run of each command (`HIST_IGNORE_ALL_DUPS`), so run counts come from the plugin's own run log and build up from the moment you install it.

### Run log

| Setting | Default | Description |
|---|---|---|
| `HISTLIST_LOG` | `~/.local/share/zsh-histlist/runs` | One line per command run: `exit-status<TAB>command`. Shared by all your shells. |
| `HISTLIST_LOG_MAX` | `5000` | Runs kept. The file is trimmed to this many once it reaches twice the size. |

The run log is used by both "successful commands only" and frequency ranking. It's only written while at least one of them is on. Deleting the file resets both. Commands with no recorded result are then shown again (with `HISTLIST_SHOW_UNKNOWN=1`).

### Advanced

| Setting | Default | Description |
|---|---|---|
| `HISTLIST_HIDE_WIDGETS` | `( '*complete*' 'menu-select' 'list-choices' 'fzf-*' )` | Widgets that hide the list while they run (completion). Patterns. |
| `HISTLIST_EDIT_WIDGETS` | `( 'self-insert*' '*delete-char*' '*kill*' 'yank*' 'bracketed-paste*' 'undo' 'redo' 'transpose-*' '*-case-word' 'capitalize-word' 'quoted-insert' )` | Widgets that count as editing the line, which brings a hidden list back. Patterns. |

### Example

```zsh
HISTLIST_MAX=10
HISTLIST_MATCH_STYLE='fg=cyan,bold'
HISTLIST_SELECTED_STYLE='fg=default,bg=238'
HISTLIST_TIME_FORMAT='%d.%m. %H:%M'
HISTLIST_OK_STATUS=( 0 130 141 )
source ~/.zsh/plugins/zsh-histlist/zsh-histlist.plugin.zsh
```

## Esc and KEYTIMEOUT

The arrow keys send codes that start with the same character as Esc. To tell a lone Esc apart from the start of an arrow key, zsh waits `KEYTIMEOUT` (in 1/100 s) after an Esc. If nothing follows, it's an Esc. zsh's default is 0.4 s, which makes closing the list feel slow, so the plugin sets `KEYTIMEOUT` to `HISTLIST_KEYTIMEOUT` before each prompt.

- **`10`** (100 ms, the default) is safe on practically any connection.
- **`1`** (10 ms) is the lowest useful value. It's fine in a local terminal, which sends an arrow-key code all at once.
- **Over a slow SSH connection** (for example a phone on mobile data), the parts of an arrow-key code can arrive further apart than a very low timeout. zsh then sees a separate Esc followed by `[A` and types those characters. If that happens, raise the value.
- Avoid `0`.

The setting applies to the whole line, not only while the list is shown, because zsh only reads `KEYTIMEOUT` when a new line starts. The only thing it affects is typing Esc and a letter as two separate key presses to get an Alt shortcut. Alt combinations from your keyboard work as usual.

Different values per machine, for example:

```zsh
[[ $LC_DEVICE_TYPE == iphone ]] && HISTLIST_KEYTIMEOUT=10 || HISTLIST_KEYTIMEOUT=1
```

## How it works

You don't need this section to use the plugin. It's here for debugging and changes.

- **Drawing the list:** the list is drawn as part of zsh's edit line (`POSTDISPLAY`) and coloured with `region_highlight`, the same way zsh-autosuggestions draws its ghost text. Because the list is part of the line, zsh handles scrolling and redrawing itself.
- **Updating:** the list is rebuilt on every redraw through a `zle-line-pre-redraw` hook. It's also rebuilt whenever zsh-autosuggestions updates its suggestion, by wrapping `_zsh_autosuggest_highlight_apply`.
- **Sharing `POSTDISPLAY` with autosuggestions:**
  - The plugin remembers exactly which text it appended, and removes only that.
  - It wraps autosuggestions' accept functions, so accepting a suggestion (→) never pastes the list into the command.
  - When autosuggestions puts back an old copy of the line, the plugin still recognises the list in it and removes it.
- **Searching:** matches come from zsh's in-memory history (`$history`), searched with a single pattern match per keystroke. No external commands run while you type.
- **Timestamps:** zsh doesn't allow `fc` while you're editing a line. So run times are read before each prompt: the whole history once per shell, then only new entries.
- **Completion:**
  - Tab stays bound to its normal widget, so zsh's completion menu and `menu select` work untouched. Only while a row is selected does Tab point to the plugin.
  - A `compprefuncs` hook clears the list from the screen when completion starts, before its menu is drawn.
- **Run log:** a `preexec` hook records the command, and a `precmd` hook (run first, so `$?` is still the command's exit status) appends `status<TAB>command`. Other shells pick up new lines at their next prompt.
- **Ctrl-C:** the plugin defines a `TRAPINT` that clears the list, because zsh skips its normal end-of-line cleanup on Ctrl-C. If you already define your own `TRAPINT`, the plugin leaves it alone. In that case a list may stay on screen after Ctrl-C.

### Functions and widgets it defines

- **Widgets:** `histlist-up`, `histlist-down`, `histlist-right`, `histlist-tab`, `histlist-enter`, `histlist-escape`, `histlist-clear`.
- **Functions and variables:** all functions and variables are prefixed `_histlist_`. Settings are prefixed `HISTLIST_`.

## Troubleshooting

**↑/↓ walk history instead of the list.** Run `bindkey '^[[A'` in a new terminal window. It should print `histlist-up`. If it shows something else, check that the plugin is sourced and that nothing rebinds the arrows to a widget other than a history one. The plugin only takes over arrows bound to history widgets.

**→, Tab or Enter behave oddly.** Check `bindkey '^[[C'`, `bindkey '^I'` and `bindkey '^M'`. They should show `histlist-right`, the widget Tab normally runs (for example `fzf-completion`; Tab only switches to `histlist-tab` while a row is selected) and `histlist-enter`. Then `echo $_histlist_right_orig $_histlist_tab_orig $_histlist_enter_orig` shows what they fall back to, for example `forward-char fzf-completion accept-line`.

**A command I use is missing from the list.** Its most recent run probably exited with a non-zero status. Check it with `grep -F 'the command' ~/.local/share/zsh-histlist/runs | tail -1`. Run it successfully once, add its exit status to `HISTLIST_OK_STATUS`, or set `HISTLIST_SUCCESS_ONLY=0`.

**No timestamps.** Check that `EXTENDED_HISTORY` is set. Entries saved before it was set have no real time.

**Esc is slow, or typing Esc then a key produces `[A`.** See [Esc and KEYTIMEOUT](#esc-and-keytimeout).

## Testing

`test/run-tests.py` runs the plugin in throwaway zsh sessions alongside your Homebrew plugins and `~/.fzf.zsh`. It uses a fake history and a plain prompt. It types scenarios (selection, Tab completion, Esc, Ctrl-C, success-only, ranking, scrolling, timestamps…) and logs the state of the edit line after each step. Your `~/.zshrc`, history and run log aren't touched.

```sh
python3 test/run-tests.py
```

Results go to `test/results.txt`, and the raw terminal output of each scenario goes to `test/raw/`. Lines starting with `!!` mark problems, such as a shell error printed on screen or zsh exiting early.

## Updating

```sh
git -C ~/.zsh/plugins/zsh-histlist pull && exec zsh
```

## Uninstalling

1. Remove the `source` line and any `HISTLIST_*` settings from `~/.zshrc`.
2. Delete the plugin: `rm -r ~/.zsh/plugins/zsh-histlist`.
3. Delete the run log: `rm -r ~/.local/share/zsh-histlist`.
4. If you removed the `bindkey` lines for ↑/↓ when installing, add them back.
5. Open a new terminal window.
