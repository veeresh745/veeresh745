#!/bin/sh
# Offline project guide. No network requests or package installs.
set -eu
case "${1:-projects}" in
  projects)
    printf '%s\n' 'Veeresh  /  Software Engineer' '' \
      'Financial sentiment   https://github.com/veeresh745/financial_sentiment' \
      'AgriNet               https://github.com/veeresh745/cfg_project' \
      'Webcam attendance     https://github.com/veeresh745/Face_Attendence' \
      'Newltr                Team newsletter project (no public link)' \
      '' 'Run ./veere.sh next for projects in development.'
    ;;
  next)
    printf '%s\n' 'Projects in development' \
      '01  Which release changed the default? Compare keyword and embedding search.' \
      '02  What happens when a worker crashes after saving a file? Replay the job.' \
      '03  Can an AI tell a slow database from a bad deployment? Test it with simulated incidents.'
    ;;
  *) printf '%s\n' 'Usage: ./veere.sh [projects|next]' >&2; exit 2 ;;
esac
