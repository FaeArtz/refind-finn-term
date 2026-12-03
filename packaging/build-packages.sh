#!/usr/bin/env bash
# Builds a .deb (Debian, Ubuntu, Mint, Pop!_OS) and a .rpm (Fedora, openSUSE) of finn-term.
# Both only put the theme into /usr/share/refind/themes/finn-term; nothing touches the ESP.
# Users then run: sudo /usr/share/refind/themes/finn-term/install.sh
#
# Usage: packaging/build-packages.sh <version> [outdir]     e.g. packaging/build-packages.sh 1.2 dist
# Needs dpkg-deb and rpmbuild (the release action installs them on ubuntu-latest).
set -euo pipefail

VERSION=${1:?usage: build-packages.sh <version> [outdir]}
VERSION=${VERSION#v}
# THEME_SRC: where the theme files are (default: this repo). The release action checks the
# tag out into a separate folder, so older tags without this script can be packaged too.
ROOT=$(cd "${THEME_SRC:-$(dirname "$0")/..}" && pwd)
OUT=$(mkdir -p "${2:-dist}" && cd "${2:-dist}" && pwd)
NAME=refind-theme-finn-term
SUMMARY="Terminal-style rEFInd theme in black, purple and pink"
URL=https://github.com/FaeArtz/refind-finn-term
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT

# 1. one staging tree with the files, the same layout as the AUR package
stage=$WORK/stage
theme=$stage/usr/share/refind/themes/finn-term
install -Dm644 -t "$theme" "$ROOT"/{theme.conf,background.png,background-windows.png,selection_big.png,selection_small.png,LICENSE-fallout-icons,LICENSE-jetbrains-mono}
install -Dm644 -t "$theme/icons" "$ROOT"/icons/*
install -Dm644 -t "$theme/fonts" "$ROOT"/fonts/*
install -Dm755 -t "$theme" "$ROOT/install.sh"
install -Dm644 -t "$stage/usr/share/doc/$NAME" "$ROOT"/{README.md,LICENSE,LICENSE-fallout-icons,LICENSE-jetbrains-mono}

HINT='finn-term is in /usr/share/refind/themes/finn-term. To copy it to your ESP and enable it in refind.conf, run: sudo /usr/share/refind/themes/finn-term/install.sh (add --windows for the dual boot variant)'

# 2. .deb: the staging tree plus a DEBIAN folder with control + postinst
deb=$WORK/deb
cp -a "$stage" "$deb"
# Debian wants the license as usr/share/doc/<package>/copyright
cp "$ROOT/LICENSE" "$deb/usr/share/doc/$NAME/copyright"
mkdir -p "$deb/DEBIAN"
cat > "$deb/DEBIAN/control" <<CTRL
Package: $NAME
Version: $VERSION
Architecture: all
Maintainer: FaeArtz <239072306+FaeArtz@users.noreply.github.com>
Recommends: refind
Section: misc
Priority: optional
Homepage: $URL
Description: $SUMMARY
 A fake boot log in the corner, CRT scanlines over everything and bracket
 selectors that glow. Installs to /usr/share/refind/themes/finn-term, run the
 install.sh there to put it on your ESP.
CTRL
printf '#!/bin/sh\nset -e\necho "%s"\n' "$HINT" > "$deb/DEBIAN/postinst"
chmod 755 "$deb/DEBIAN/postinst"
# xz instead of the zstd default of newer dpkg, so Debian 11 and other older dpkg can read it
dpkg-deb -Zxz --root-owner-group --build "$deb" "$OUT/${NAME}_${VERSION}_all.deb"

# 3. .rpm: a small spec that copies the staging tree
top=$WORK/rpm
mkdir -p "$top"/{SPECS,BUILD,RPMS,SOURCES,SRPMS}
cat > "$top/SPECS/$NAME.spec" <<SPEC
Name:      $NAME
Version:   $VERSION
Release:   1
Summary:   $SUMMARY
License:   MIT AND OFL-1.1
URL:       $URL
BuildArch: noarch

%description
A fake boot log in the corner, CRT scanlines over everything and bracket
selectors that glow. Installs to /usr/share/refind/themes/finn-term, run the
install.sh there to put it on your ESP.

%install
cp -a $stage/. %{buildroot}/

%post
echo "$HINT"

%files
/usr/share/refind/themes/finn-term
%doc /usr/share/doc/$NAME
SPEC
rpmbuild --quiet --define "_topdir $top" -bb "$top/SPECS/$NAME.spec"
cp "$top"/RPMS/noarch/*.rpm "$OUT/"

ls -1 "$OUT"
