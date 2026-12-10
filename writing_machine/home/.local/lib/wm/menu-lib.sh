# Helpers for writer-menu (sourced). W, T and NEWT_COLORS are set by writer-menu.
battery() { cat /sys/class/power_supply/BAT*/capacity 2>/dev/null | head -1; }
# status (the menu header with the ghost companion) is in menu-extras.sh
GO_HOME=$HOME/.cache/go-home      # left by the Search key (homekey service): unwind to the main menu
home_pressed() { [ -e "$GO_HOME" ]; }
pause() { home_pressed || { read -rsn1 -p "Press any key to go back."; echo; }; }
msg() { home_pressed && return 1; whiptail --title "$1" --scrolltext --msgbox "$2" 22 76; }
ask() { whiptail --title "$1" --inputbox "$2" 10 70 "${3:-}" 3>&1 1>&2 2>&3; }

pick_file() {  # pick_file TITLE 'ext1|ext2'
  local items=() f
  while IFS= read -r f; do items+=("$f" ""); done < <(cd "$W" && find . -path ./exports -prune -o \
      -path ./templates -prune -o -path ./.git -prune -o -type f -regextype egrep \
      -regex ".*\.($2)$" -printf '%T@ %P\n' | sort -rn | cut -d' ' -f2- | head -40)
  [ ${#items[@]} -eq 0 ] && { msg "$1" "No matching files in ~/writing yet."; return 1; }
  whiptail --title "$1" --menu "Most recent first" 22 76 14 "${items[@]}" 3>&1 1>&2 2>&3
}

pick_style() {
  local items=() n d
  while IFS=$'\t' read -r n d; do items+=("$n" "$d"); done < "$T/STYLES.txt"
  whiptail --title "$1" --menu "Choose a style" 20 76 10 "${items[@]}" 3>&1 1>&2 2>&3
}

new_document() {
  local style name file
  style=$(pick_style "New document") || return
  name=$(ask "New document" "File name (saved in ~/writing, as a Word .docx):") || return
  [ -z "$name" ] && return
  if [ "$style" = latex-article ]; then
    file="$W/${name%.tex}.tex"
    [ -e "$file" ] && { msg "New document" "$file already exists."; return; }
    cp "$T/latex/article.tex" "$file"; tex "$file"; return
  fi
  file="$W/${name%.docx}.docx"
  [ -e "$file" ] && { msg "New document" "$file already exists."; return; }
  cp "$T/$style.docx" "$file"
  wp "$file"
}

convert_any() {
  local f to style=""
  f=$(pick_file "Convert a document" "md|markdown|txt|docx|odt|tex|html|epub|rtf") || return
  to=$(whiptail --title "Convert $f" --menu "To" 18 60 8 docx "Word" pdf "PDF" odt "OpenDocument" \
       tex "LaTeX" md "Markdown" html "Web page" epub "E-book" txt "Plain text" 3>&1 1>&2 2>&3) || return
  if [[ $to =~ ^(docx|odt|pdf)$ && ! $f =~ \.(tex|docx|odt)$ ]]; then
    style=$(pick_style "Style (Esc for none)") || style=""
    [ "$style" = latex-article ] && style=""
  fi
  msg "Convert" "$(cd "$W" && convert-doc "$f" "$to" $style 2>&1)"
}

export_markdown() {
  local f fmt style
  f=$(pick_file "Export to Word / PDF" "md|markdown|txt") || return
  fmt=$(whiptail --title "Export $f" --menu "Format" 12 60 3 both "Word and PDF" docx "Word only" \
        pdf "PDF only" 3>&1 1>&2 2>&3) || return
  style=$(pick_style "Style for $f") || return
  msg "Export" "$(cd "$W" && export-doc "$f" "$fmt" "$style" 2>&1)"
}

lookup() {
  local w
  w=$(ask "Dictionary & thesaurus" "Word to look up:") || return
  [ -z "$w" ] && return
  msg "$w" "$(define "$w" 2>&1)"
}

brightness() {
  local v
  v=$(whiptail --title "Screen brightness" --menu "" 14 40 6 100 "Full" 70 "Bright" 45 "Medium" \
      25 "Dim" 10 "Night" 3>&1 1>&2 2>&3) || return
  brightnessctl -q set "$v%" 2>/dev/null || sudo -n brightnessctl -q set "$v%"
}


volume() {
  local v
  v=$(whiptail --title "Volume" --menu "" 14 40 6 100 "Loud" 75 "Normal" 50 "Quiet" 25 "Very quiet" 0 "Mute" \
      3>&1 1>&2 2>&3) || return
  amixer -q -c PCH sset Master "$v%" unmute 2>/dev/null; amixer -q -c PCH sset Speaker unmute 2>/dev/null
  amixer -q -c PCH sset Headphone unmute 2>/dev/null; [ "$v" = 0 ] && amixer -q -c PCH sset Master mute
}

wiki() {
  local zim part
  zim=$(ls /media/library/wikipedia/*.zim 2>/dev/null | head -1)
  part=$(ls /media/library/wikipedia/*.zim.part 2>/dev/null | head -1)
  if [ -z "$zim" ] && [ -n "$part" ]; then        # still downloading (or stopped by a restart: resume it)
    systemctl --user is-active -q wiki-download ||
      systemd-run --user --unit=wiki-download ~/.local/bin/wiki-download "$(basename "${part%.part}")" >/dev/null 2>&1
    msg "Offline Wikipedia" "Still downloading: $(du -h "$part" | cut -f1) of about 49G.\n\n$(tail -2 ~/logs/wiki-download.log)"
    return
  fi
  [ -z "$zim" ] && { msg "Offline Wikipedia" "Wikipedia is not on this machine yet (it lives on the memory card).\n\nIs the card in?"; return; }
  wiki-reader || msg "Offline Wikipedia" "The reader could not start. See ~/logs/wiki-reader.log"
}

backup_now() {      # System > Back up now: save, push, then say plainly where things stand
  local head remote when
  writing-backup
  head=$(git -C ~/writing rev-parse HEAD 2>/dev/null)
  remote=$(timeout 20 git -C ~/writing ls-remote origin main 2>/dev/null | cut -f1)
  when=$(git -C ~/writing log -1 --format='%cd' --date=format:'%A %H:%M' 2>/dev/null)
  if [ -n "$remote" ] && [ "$remote" = "$head" ]; then
    msg "Backup" "All your writing is safely on the Mac mini.\n\nNewest saved version: $when.\n(Checked with the mini just now.)"
  elif [ -z "$remote" ]; then
    msg "Backup" "The Mac mini can't be reached right now (Wi-Fi off, or the mini asleep).\n\nYour writing is saved on this machine and will be copied over automatically when the mini is back."
  else
    msg "Backup" "The copy to the Mac mini didn't finish. It will try again within 2 minutes.\n\n$(tail -2 ~/logs/writing-backup.log)"
  fi
}
