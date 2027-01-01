# waits until no other heavy container of ours runs
while docker ps --format "{{.Names}}" | grep -qE "^(tr|wm)-" || tasklist | grep -qiE "bellfall|twincity3d"; do sleep 3; done
