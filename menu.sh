#!/data/data/com.termux/files/usr/bin/bash
while true; do
    echo
    echo "Remote"
    echo "1  🟢 OpenCode + Remote starten"
    echo "2  🚀 Remote verbinden"
    echo "3  🔄 Remote neu verbinden"
    echo "4  🔴 Remote trennen"
    echo "5  📊 Verbindungsstatus"
    echo "6  📱 OpenCode nur lokal starten"
    echo "7  🔐 Cloudflare anmelden"
    echo "8  📋 Protokoll"
    echo "0  Beenden"
    read -r -p "Auswahl: " choice || exit 0
    case "$choice" in
        1) exec bash "$HOME/start-dev.sh" --macbridge ;;
        2) macbridge start && macbridge check ;;
        3) macbridge restart && macbridge check ;;
        4) macbridge stop ;;
        5) macbridge status ;;
        6) exec bash "$HOME/start-dev.sh" ;;
        7) macbridge login && macbridge check ;;
        8) macbridge logs ;;
        0) exit 0 ;;
        *) echo "Bitte 0 bis 8 wählen." ;;
    esac
done
