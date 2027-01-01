export MSYS_NO_PATHCONV=1
cd /d/Work/GAME/prototype3d/tools/ai
docker build -q -t mmorpg-triposg . &
docker run --rm --name tr-weights --memory 1g -v mmorpg-ai:/w python:3.12-slim sh -c "pip install -q --root-user-action=ignore huggingface_hub && python -c \"from huggingface_hub import snapshot_download as s; s('VAST-AI/TripoSG', revision='2c1c516d22d58db486a058d98d31bb6177344e06', local_dir='/w/TripoSG')\" && du -sm /w/TripoSG" 2>&1 | tail -3 &
wait; docker images mmorpg-triposg; df -h /c /d | tail -2; echo GOT
