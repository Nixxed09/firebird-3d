#!/bin/sh
# Puts the last six pictures (v03 to v08) from tools/ue-bell.ps1 on one sheet: tools/sheet.sh <folder>
cd "$1" && ffmpeg -y -loglevel error -i v03.png -i v04.png -i v05.png -i v06.png -i v07.png -i v08.png -filter_complex "[0]scale=960:-1[a];[1]scale=960:-1[b];[2]scale=960:-1[c];[3]scale=960:-1[d];[4]scale=960:-1[e];[5]scale=960:-1[f];[a][b]hstack[x];[c][d]hstack[y];[e][f]hstack[z];[x][y][z]vstack=3" -frames:v 1 sheet.jpg
