B="/c/Program Files/Blender Foundation/Blender 4.5/blender.exe"; cd /c/FBExport/w
for s in "$@"; do "$B" -b --python C:/FBExport/w/$s 2>&1 | grep -E "FB_|Error|line [0-9]+" | grep -v FBXElem | cut -c1-240; done
