#!/bin/sh
# Fixed release archives for qualified hosts, verified before executable extraction.
set -eu
security_archive_suffix=tar.gz
security_binary_suffix=
case "$(uname -s)/$(uname -m)" in
    Darwin/arm64)
        gitleaks_asset=darwin_arm64
        gitleaks_sha=b40ab0ae55c505963e365f271a8d3846efbc170aa17f2607f13df610a9aeb6a5
        actionlint_asset=darwin_arm64
        actionlint_sha=c19eed4942963cf37dd058dd5ad3871ad2c655062234de539cabc8405ad27342
        ;;
    Linux/x86_64)
        gitleaks_asset=linux_x64
        gitleaks_sha=551f6fc83ea457d62a0d98237cbad105af8d557003051f41f3e7ca7b3f2470eb
        actionlint_asset=linux_amd64
        actionlint_sha=6bfe0f49f0e108b9b23732baf7de63bfa4d89174fa40f9cb98feb9676df3318f
        ;;
    Linux/aarch64)
        gitleaks_asset=linux_arm64
        gitleaks_sha=e4a487ee7ccd7d3a7f7ec08657610aa3606637dab924210b3aee62570fb4b080
        actionlint_asset=linux_arm64
        actionlint_sha=81fa498f30f5dfadcc87fff0ff073281703fc56e9b50bc523b415c69aef0cccc
        ;;
    MINGW*/x86_64)
        gitleaks_asset=windows_x64
        gitleaks_sha=d29144deff3a68aa93ced33dddf84b7fdc26070add4aa0f4513094c8332afc4e
        actionlint_asset=windows_amd64
        actionlint_sha=7a0e1a2466029df6b57e0e2690951a05339d05155fb7a4be80a8b14dc81586b8
        security_archive_suffix=zip
        security_binary_suffix=.exe
        ;;
    *)
        echo 'Unsupported security-scanner host' >&2
        exit 1
        ;;
esac
root=$(git rev-parse --show-toplevel)
destination="$root/.security-tools"
mkdir -p "$destination"
temporary=$(mktemp -d)
trap 'rm -rf "$temporary"' EXIT HUP INT TERM
verify_archive() {
    if command -v sha256sum >/dev/null 2>&1; then
        echo "$1  $2" | sha256sum -c -
    else
        echo "$1  $2" | shasum -a 256 -c -
    fi
}
extract_binary() {
    if [ "$security_archive_suffix" = zip ]; then
        unzip -p "$temporary/$1.zip" "$1.exe" > "$temporary/$1.exe"
    else
        tar -xzf "$temporary/$1.tar.gz" -C "$temporary" "$1"
    fi
}
curl --fail --location --connect-timeout 20 --max-time 120 --retry 3 --retry-delay 2 --retry-max-time 180 "https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_${gitleaks_asset}.${security_archive_suffix}" -o "$temporary/gitleaks.$security_archive_suffix"
verify_archive "$gitleaks_sha" "$temporary/gitleaks.$security_archive_suffix"
extract_binary gitleaks
curl --fail --location --connect-timeout 20 --max-time 120 --retry 3 --retry-delay 2 --retry-max-time 180 "https://github.com/kjanat/actionlint/releases/download/v1.17.1/actionlint_1.17.1_${actionlint_asset}.${security_archive_suffix}" -o "$temporary/actionlint.$security_archive_suffix"
verify_archive "$actionlint_sha" "$temporary/actionlint.$security_archive_suffix"
extract_binary actionlint
install -m 755 "$temporary/gitleaks$security_binary_suffix" "$destination/gitleaks$security_binary_suffix"
install -m 755 "$temporary/actionlint$security_binary_suffix" "$destination/actionlint$security_binary_suffix"
