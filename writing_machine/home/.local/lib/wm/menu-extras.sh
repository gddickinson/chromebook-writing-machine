# Writing menu extras (sourced by writer-menu after menu-lib.sh and menu-sections.sh):
# the ghost companion in the header (status), the daily-goal celebration, Lock & PIN, Radio, the daily card.

# --- the ghost companion -----------------------------------------------------------------------------
ghost_mood() {   # sets EYES and SAY from the battery, the heat, today's words, the streak and the time of day
  local line words goal streak hour cap st temp z t
  line=$(wordcount today 2>/dev/null | head -1)          # "Today: 34 / 500 words   Streak: 2 days"
  words=$(sed -n 's/^Today: \([0-9]*\) .*/\1/p' <<<"$line"); goal=$(sed -n 's/^Today: [0-9]* \/ \([0-9]*\).*/\1/p' <<<"$line")
  streak=$(sed -n 's/.*Streak: \([0-9]*\).*/\1/p' <<<"$line"); hour=$((10#$(date +%H)))
  words=${words:-0}; goal=${goal:-500}; streak=${streak:-0}
  cap=$(battery); st=$(cat /sys/class/power_supply/BAT0/status 2>/dev/null); temp=0
  for z in /sys/class/thermal/thermal_zone*; do      # the processor only (pch_haswell always reads 90 here)
    [ "$(cat "$z/type" 2>/dev/null)" = x86_pkg_temp ] && t=$(cat "$z/temp" 2>/dev/null) && temp=$(( ${t:-0} / 1000 ))
  done
  if [ "$st" = Discharging ] && [ "${cap:-100}" -le 15 ]; then
    EYES="x  x"; SAY="I'm fading... only $cap% battery left. Please plug me in (your work is backed up)."
  elif [ "$temp" -ge 80 ]; then
    EYES="@  @"; SAY="Phew, it's hot in here ($temp °C). If things feel slow, close a big app."
  elif [ "$words" -ge "$goal" ]; then
    EYES="^  ^"; SAY="You reached your goal today: $words words. Brilliant!"
  elif [ "$hour" -lt 6 ] || [ "$hour" -ge 23 ]; then
    EYES="-  -"; SAY="It's late... even ghosts need sleep. Save your work and rest."
  elif [ "$streak" -ge 3 ]; then
    EYES="*  *"; SAY="$streak days in a row! Keep the streak going: $((goal - words)) words to go."
  elif [ "$words" -gt 0 ]; then
    EYES="o  o"; SAY="Good going: $((goal - words)) words to go today."
  else
    local hello="Good evening"; [ "$hour" -lt 12 ] && hello="Good morning"
    [ "$hour" -ge 12 ] && [ "$hour" -lt 18 ] && hello="Good afternoon"
    EYES="o  o"; SAY="$hello! $(ghost-today line 2>/dev/null || echo 'Ready to write?')"
  fi
}

status() {
  local b last v radio i
  v=$(amixer -c PCH sget Master 2>/dev/null | grep -o '\[[0-9]*%\] .*\[o[nf]*\]' | head -1 | sed 's/\[\([0-9]*%\)\].*\[off\]/muted/; s/\[\([0-9]*%\)\].*/\1/')
  b=$(battery); last=$(cut -c12-16 ~/.cache/last-backup 2>/dev/null); radio=$(radio now 2>/dev/null)
  ghost_mood
  local ghost=(" .--. " "($EYES)" "|    |" "'vvvv'" "      ") lines=()
  lines+=("$(date '+%A %e %B, %H:%M')   Battery: ${b:-?}%   Volume: ${v:-?}   Last backup: ${last:-not yet}")
  lines+=("Esc or Back = back     Search = this menu, from anywhere     Search + top row = F1-F10")
  lines+=("$(wordcount today 2>/dev/null | head -1)${radio:+     Radio: ${radio:0:50}}")
  lines+=("$(head -1 ~/.cache/mini-line.txt 2>/dev/null)")
  lines+=("\"$SAY\"")
  for i in 0 1 2 3 4; do printf '%s   %s\n' "${ghost[$i]}" "${lines[$i]}"; done
}

celebrate() {    # once a day, when the daily goal is first reached
  local flag=~/.cache/celebrated-$(date +%F) line words goal
  [ -e "$flag" ] && return
  line=$(wordcount today 2>/dev/null | head -1)
  words=$(sed -n 's/^Today: \([0-9]*\) .*/\1/p' <<<"$line"); goal=$(sed -n 's/^Today: [0-9]* \/ \([0-9]*\).*/\1/p' <<<"$line")
  [ -n "$words" ] && [ -n "$goal" ] && [ "$words" -ge "$goal" ] || return
  touch "$flag"
  msg "Goal reached!" "
        .--.          .--.          .--.
       (^  ^)  \\o/   (^  ^)  \\o/   (^  ^)
       |    |   |    |    |   |    |    |
       'vvvv'  / \\   'vvvv'  / \\   'vvvv'

   You wrote $words words today (goal: $goal).
   The ghosts are dancing. Well done!"
}

# --- Lock & PIN -------------------------------------------------------------------------------------------
lock_settings() {
  local c state p1 p2
  while true; do
    state="The lock is OFF: anyone who opens the lid can use the machine."
    [ "$(sudo ghost-lock --status 2>/dev/null)" = on ] && state="The lock is ON: your PIN is needed at start-up and after the lid is closed."
    c=$(sub "Lock & PIN" "$state" \
        p "Set or change PIN    4 to 12 digits" \
        l "Lock now" \
        o "Turn the lock off") || return
    case $c in
      p) p1=$(whiptail --title "New PIN" --passwordbox "Type a PIN of 4 to 12 digits:" 9 50 3>&1 1>&2 2>&3) || continue
         p2=$(whiptail --title "New PIN" --passwordbox "Type it again:" 9 50 3>&1 1>&2 2>&3) || continue
         if [ "$p1" != "$p2" ]; then msg "PIN" "The two PINs were different. Nothing changed."
         else msg "PIN" "$(printf '%s\n' "$p1" | sudo ghost-lock --set-pin)\n\nForgot it? From the laptop: ssh george@chromebook.local, then sudo ghost-lock --remove"; fi ;;
      l) if [ "$(sudo ghost-lock --status)" = on ]; then sudo systemctl start ghost-lock; else msg "Lock" "Set a PIN first."; fi ;;
      o) whiptail --yesno "Turn the lock off?" 8 40 && msg "Lock" "$(sudo ghost-lock --remove)" ;;
    esac
  done
}

# --- Radio --------------------------------------------------------------------------------------------------
radio_menu() {
  local items=() n c now i=0 names=()
  while IFS= read -r n; do i=$((i + 1)); names[$i]=$n; items+=("$i" "$n"); done < <(radio list)
  while true; do
    now=$(radio now 2>/dev/null)
    c=$(sub "Radio" "${now:+Playing: $now}${now:-Choose a station. It keeps playing while you write.}" \
        s "Stop the radio" "${items[@]}") || return
    if [ "$c" = s ]; then radio stop; else radio play "${names[$c]}"; sleep 2; fi
  done
}

today_card() {   # tall box: the whole card fits on tty1 (48 rows) without scrolling
  home_pressed && return 1
  whiptail --title "The ghost's day" --scrolltext --msgbox "$(ghost-today 2>/dev/null || echo 'The daily card is not available.')" 40 90
}

about_machine() {   # System > About this machine: battery health, temperatures, storage, devices
  home_pressed && return 1
  whiptail --title "About this machine" --scrolltext --msgbox "$(machine-info 2>/dev/null)" 36 112
}
