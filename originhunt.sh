#!/bin/bash
# 🎯 originhunt — شکار IP اوریجین برای دور زدن CDN (روی هاست لینوکس؛ ۱ ساب‌رکوئست به‌جای ~۴۵)
d="${1#http://}"; d="${d#https://}"; d="${d%%/*}"
[ -z "$d" ] && { echo "usage: originhunt <domain>"; exit 2; }
cf='^(104\.(1[6-9]|2[0-9]|3[01])\.|172\.(6[4-9]|7[01])\.|108\.162\.|131\.0\.72\.|141\.101\.|162\.158\.|173\.245\.|188\.114\.|190\.93\.|197\.234\.|198\.41\.|199\.27\.)'
echo "originhunt (wolf) → $d"
echo "========================================"
subs=$(curl -s --max-time 12 "https://crt.sh/?q=%25.$d&output=json" | grep -oE '"name_value":"[^"]+"' | cut -d'"' -f4 | sed 's/\\n/\n/g' | grep -v '^\*' | sort -u | head -25)
mx=$(dig +short MX "$d" | awk '{print $2}' | sed 's/\.$//')
found=0; last=""
for h in "$d" "www.$d" "mail.$d" "direct.$d" "origin.$d" "ftp.$d" "cpanel.$d" "dev.$d" "staging.$d" $subs $mx; do
  for ip in $(dig +short A "$h" | grep -E '^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$'); do
    if echo "$ip" | grep -qE "$cf"; then
      printf '%-34s %-16s [CDN]\n' "$h" "$ip"
    else
      printf '%-34s %-16s ⭐ شبه‌اوریجین!\n' "$h" "$ip"; found=1; last="$ip"
    fi
  done
done | sort -u
echo "========================================"
if [ "$found" = 1 ]; then
  echo "🎯 نامزد اوریجین پیدا شد — تأیید با دورزدن CDN:"
  echo "curl -sk --resolve $d:443:$last https://$d/ | head -20"
else
  echo "هیچ IP غیر-CDN پیدا نشد — اوریجین خوب پنهان شده (بردار بعدی: DNS history)"
fi
