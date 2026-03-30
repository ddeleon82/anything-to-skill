#!/usr/bin/env bash
# check_deps.sh — Verify all anything-to-skill dependencies are installed
set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

MISSING=0

check_cmd() {
    local cmd="$1"
    local install_hint="$2"
    if command -v "$cmd" &> /dev/null; then
        echo -e "${GREEN}✓${NC} $cmd found: $(command -v "$cmd")"
    else
        echo -e "${RED}✗${NC} $cmd not found"
        echo -e "  Install: ${YELLOW}${install_hint}${NC}"
        MISSING=$((MISSING + 1))
    fi
}

check_python_pkg() {
    local pkg="$1"
    local install_hint="$2"
    if python3 -c "import $pkg" 2>/dev/null; then
        echo -e "${GREEN}✓${NC} Python: $pkg"
    else
        echo -e "${RED}✗${NC} Python: $pkg not found"
        echo -e "  Install: ${YELLOW}${install_hint}${NC}"
        MISSING=$((MISSING + 1))
    fi
}

echo "=== anything-to-skill dependency check ==="
echo ""
echo "System tools:"
check_cmd "yt-dlp" "brew install yt-dlp  (or pip install yt-dlp)"
check_cmd "ffmpeg" "brew install ffmpeg"
check_cmd "python3" "brew install python3"
echo ""
echo "Python packages:"
check_python_pkg "youtube_transcript_api" "pip install youtube_transcript_api"
check_python_pkg "whisper" "pip install openai-whisper  (base model: 142MB, or use tiny: 75MB)"
echo ""

if [ "$MISSING" -gt 0 ]; then
    echo -e "${RED}$MISSING dependencies missing.${NC} Install them and run this script again."
    echo ""
    echo "Quick install (all Python deps):"
    echo "  pip install -r requirements.txt"
    exit 1
else
    echo -e "${GREEN}All dependencies satisfied.${NC} Ready to use anything-to-skill."
    exit 0
fi
