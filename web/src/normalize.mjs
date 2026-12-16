/** Shared text-normalisation contract — must stay identical to normalize.py. */
const TRIM = "\t\n\v\f\r \x1c\x1d\x1e\x1f\x85\xa0"
  + "            "
  + "    　﻿";
const SET = new Set([...TRIM]);

export function trim(text) {
  const chars = [...text];
  let a = 0;
  let b = chars.length;
  while (a < b && SET.has(chars[a])) a++;
  while (b > a && SET.has(chars[b - 1])) b--;
  return chars.slice(a, b).join('');
}

export const fold = text => trim(text).normalize('NFKC').toLowerCase();
