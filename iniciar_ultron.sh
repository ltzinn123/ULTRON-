#!/data/data/com.termux/files/usr/bin/bash

cd /data/data/com.termux/files/home/ULTRON || exit 1

if ! curl -fsS --max-time 2 http://127.0.0.1:5000/ >/dev/null 2>&1; then
    nohup /data/data/com.termux/files/usr/bin/python servidor.py >> logs/servidor.log 2>&1 </dev/null &
fi
