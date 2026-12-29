set -eu
cd /root/hello-robot/outputs/Hello-Robot-2026-12-29/runs
server=
stop_server() {
    if [ -n "$server" ]; then
        kill "$server" 2>/dev/null || true
        wait "$server" || true
        server=
    fi
}
trap stop_server EXIT
for n in 10 50; do
    out=paired$n
    mkdir "$out"
    sed '/server2.pid/d' serve14.sh > "$out/start.sh"
    bash "$out/start.sh" > "$out/server.log" 2>&1 &
    server=$!
    for ((i=0;i<120;i++)); do
        if grep -q 'server listening' "$out/server.log"; then break; fi
        if ! kill -0 "$server"; then tail -30 "$out/server.log"; exit 1; fi
        sleep 1
    done
    grep 'server listening' "$out/server.log"
    timeout 240 bash record.sh "$out" "$n" "$((200 / n))"
    stop_server
done
