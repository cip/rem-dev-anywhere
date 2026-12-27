#!/data/data/com.termux/files/usr/bin/bash

echo "Starte OpenCode V2 ..."

if ! curl -fsS --connect-timeout 1 --max-time 2 -o /dev/null http://127.0.0.1:4096/ >/dev/null 2>&1; then
    if ! opencode service start; then
        echo "OpenCode-Service konnte nicht gestartet werden." >&2
        exit 1
    fi
fi

echo "Warte auf den OpenCode-Service ..."
ready=0
for _ in {1..30}; do
    if curl -fsS --connect-timeout 1 --max-time 2 -o /dev/null http://127.0.0.1:4096/ >/dev/null 2>&1; then
        ready=1
        break
    fi
    sleep 1
done

if [[ "$ready" -ne 1 ]]; then
    echo "OpenCode-Service ist nicht erreichbar." >&2
    exit 1
fi

if [[ "${1:-}" == --macbridge ]]; then
    echo "Verbinde Remote-Server ..."
    if ! macbridge start || ! macbridge check; then
        echo "Verbindung unvollständig. Details: macbridge status"
    fi
fi

echo "Öffne die native OpenCode-App ..."
launch=$(am start -W \
    -a android.intent.action.MAIN \
    -c android.intent.category.LAUNCHER \
    -n ai.opencode.mobilecode/ai.opencode.app.MainActivity 2>&1)
result=$?
if (( result != 0 )); then
    printf '%s\n' "$launch" >&2
    exit "$result"
fi
while IFS= read -r line; do
    case "$line" in
        "Starting: Intent {"*|"") ;;
        "Warning: Activity not started, intent has been delivered to currently running top-most instance."|"Warning: Activity not started, its current task has been brought to the front.")
            echo "OpenCode ist bereits geöffnet." ;;
        *) printf '%s\n' "$line" ;;
    esac
done <<< "$launch"
