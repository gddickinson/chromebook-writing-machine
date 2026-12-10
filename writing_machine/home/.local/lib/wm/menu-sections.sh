# Section menus for writer-menu (sourced). Esc/Back returns to the main menu; so does the Search key (go-home flag).
sub() { home_pressed && return 1; whiptail --title "$1" --cancel-button "Back" --menu "$2" 22 76 12 "${@:3}" 3>&1 1>&2 2>&3; }

menu_tools() {
  while c=$(sub "Dictionary & tools" "" \
      e "Export Markdown...   to Word / PDF in a chosen style" \
      c "Convert...           any of Word, LaTeX, Markdown, PDF, web, e-book" \
      d "Dictionary           definitions and synonyms" \
      s "Writing stats        daily word counts and streak" \
      g "Daily goal           change your word goal" \
      p "Page scanner         hold a page up to the camera: picture + text"); do
    case $c in
      e) export_markdown ;; c) convert_any ;; d) lookup ;; p) scanner ;;
      s) wordcount update; msg "Writing stats" "$(wordcount report)" ;;
      g) g=$(ask "Daily goal" "Words per day:" "$(cat "$W/.writing-goal" 2>/dev/null || echo 500)") &&
           [[ $g =~ ^[0-9]+$ ]] && wordcount goal "$g" >/dev/null ;;
    esac
  done
}

menu_read() {
  while c=$(sub "Read" "" \
      f "Research feeds       PubMed searches, bioRxiv, journals (newsboat)" \
      w "Web                  text-only browser (w3m), no distractions" \
      k "Offline Wikipedia    from the memory card" \
      d "Dictionary           definitions and synonyms"); do
    case $c in
      f) clear; newsboat -r ;; w) clear; browse ~/.local/share/start.html ;; k) clear; wiki ;; d) lookup ;;
    esac
  done
}

menu_organise() {
  while c=$(sub "Organise" "" \
      c "Calendar & to-do     calcurse" \
      k "Calculator           touch keys or type; history tape" \
      g "Graphs               plot formulas and data, fits, send to the TI-84" \
      t "TI-84 Link           your TI-84 on USB: screen, keys, programs, lists" \
      s "Writing stats        daily word counts and streak"); do
    case $c in
      c) clear; calcurse ;; k) calc ;; g) graph ;; t) ti84 ;; s) wordcount update; msg "Writing stats" "$(wordcount report)" ;;
    esac
  done
}

menu_play() {
  while c=$(sub "Play" "" \
      s "Ghost Synth          touch instrument, ambient, drums, recording, mic" \
      r "Radio                stations that keep playing while you write" \
      d "Drawing pad          paint with your finger" \
      m "World map            where you are (GPS on USB, or estimated)" \
      k "Sky tonight          stars, planets and the Moon above you now" \
      f "Funny portraits      the camera as a funhouse mirror" \
      t "Typing tutor         lessons and speed tests (gtypist)" \
      v "Volume"); do
    case $c in
      s) synth ;; r) radio_menu ;; d) drawpad ;; m) world-map ;; k) sky ;; f) portraits ;; t) clear; gtypist ;; v) volume ;;
    esac
  done
}

menu_connect() {
  while c=$(sub "Connect" "$(cat ~/.cache/mini-line.txt 2>/dev/null)" \
      k "Claude               AI assistant that can work on this machine" \
      t "Terminal             full Unix terminal with tmux" \
      j "Jobs on the Mac mini what's running, finished jobs" \
      r "Robot console        talk to the robot, its memory and status" \
      l "Remote login         a full session on the mini or laptop"); do
    case $c in
      k) ask-claude ;; t) term ;; j) jobs-monitor; msg "Mac mini" "$(jobs-monitor show)" ;;
      r) clear; esc-wrap --send '\x04' -- robot-console; pause ;; l) clear; remote ;;
    esac
  done
}

menu_system() {
  while c=$(sub "System" "" \
      b "Back up now          copy writing to the Mac mini" \
      l "Brightness" \
      v "Volume" \
      k "Lock & PIN           lock with a PIN at start-up and lid close" \
      a "About this machine   battery health, temperatures, storage, devices" \
      x "Command prompt       (type 'menu' to come back)" \
      p "Power off"); do
    case $c in
      b) backup_now ;;
      l) brightness ;; v) volume ;; k) lock_settings ;; a) about_machine ;;
      x) clear; echo "Type 'menu' to return to the writing menu."; exit 0 ;;
      p) whiptail --yesno "Back up and power off?" 8 40 && { writing-backup; sudo poweroff; } ;;
    esac
  done
}
