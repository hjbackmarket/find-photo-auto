@echo off
echo Starting App...
py video_builder.py
if %errorlevel% neq 0 (
    python video_builder.py
)
pause