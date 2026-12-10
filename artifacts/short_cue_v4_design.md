# Version-shape signal: design reading on spent data (Dec 10)

Spent benign identifiers: 148; Dec 8's v2 flags 20 of them. Design seed 424242: v2 recall 0.9103 of 3,000 secrets.

Grid: 288 cells; selection = most flags removed with design recall >= 0.905.

**Selected:** stem >= 2, suffix <= 2, trailing digits <= 1, stem score < 4.5: removes 10 of the spent flags, loses 13 design positives (recall 0.9060).

Removed: `asa5525x`, `secp384r1`, `secp521r1`, `llama370b`, `suse15sp5`, `isr4331k9`, `idrac9fw`, `ed25519sk`, `llama318b`, `gemma29b`

Left: `pbkdf2hmac`, `gpt4turbo`, `ios17beta3`, `aruba6300m`, `rtx3090ti`, `a100sxm4`, `xeon8380h`, `aes128gcm`, `pbkdf2sha1`, `qwen2vl7b`

Shape alone (no stem score), widest cell: stem >= 1, suffix <= 5, trailing digits <= 1, stem score none: removes 19 of the spent flags, loses 530 design positives (recall 0.7337).

Shape alone, best-recall cell: stem >= 3, suffix <= 2, trailing digits <= 1, stem score none: removes 12 of the spent flags, loses 209 design positives (recall 0.8407).
