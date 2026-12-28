#!/bin/bash
# Start the sandbox fresh, load the chunk by Leon's grave (-2396 4858, where a Keep Kayra starts), record the slow tick, stop.
# Usage: sb-chunktest.sh <label>   (results in /root/rr-work/structs/<label>.txt and .sparkprofile)
S=/root/rr-work/sandbox; L=$1; O=/root/rr-work/structs/$L
c(){ printf '%s\n' "$1" | docker exec -i rr-sandbox sh -c 'cat > /tmp/c'; }
rm -f $S/sandbox-console.log; /root/rr-work/sb-start.sh >/dev/null; sleep 5
for i in $(seq 1 90); do grep -q "Done (" $S/sandbox-console.log 2>/dev/null && break; sleep 4; done
sleep 40; c "spark profiler start --only-ticks-over 500"; sleep 15
N=$(wc -l < $S/sandbox-console.log); echo "load $(date -u +%T)" > $O.txt
c "forceload add -2396 4858"; sleep 35
tail -n +$N $S/sandbox-console.log | grep -a "Can't keep up\|force loaded" >> $O.txt
c "forceload remove -2396 4858"; c "spark profiler stop --save-to-file"; sleep 8
P=$(ls -t $S/config/spark/*.sparkprofile | head -1); cp $P $O.sparkprofile
python3 /root/ranchandrails/tools/sparkwindows.py $O.sparkprofile >> $O.txt
python3 /root/ranchandrails/tools/sparkcaller.py $O.sparkprofile $(python3 /root/ranchandrails/tools/sparkwindows.py $O.sparkprofile | sort -k4 -n | tail -1 | awk '{print substr($2,1,5)}') 4 2>&1 | cut -c1-200 >> $O.txt
c "stop"; for i in $(seq 1 60); do docker ps -q --filter name=rr-sandbox | grep -q . || break; sleep 3; done
echo done >> $O.txt
