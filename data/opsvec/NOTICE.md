# Stack Exchange data: attribution and licence (ops-usage word neighbours)

`ops_neighbours.json.gz` is a table of word statistics: for 9,802 lowercase words of
Server Fault and Unix & Linux prose, up to 3 corpus words of this repository whose
ops-usage vectors are closest, each with a cosine and a rank score. The vectors were
computed from positive-PMI word co-occurrence counts reduced by truncated SVD. The table
holds **no vectors, no post text, no titles, no user names and no post ids**. Each entry
is a word plus numbers. The archives it was built from are not in this repository. Their
sizes and the SHA-256 of their first MiB are in the table's `meta.raw`.

- **Source:** the Stack Exchange data dump of 2024-04
  (<https://archive.org/details/stackexchange>). Questions and non-negative-score answers
  of `Posts.xml` were read by `scripts/build_ops_vectors.py`. Questions in the
  QA-translation test split and their answers were skipped.
- **Attribution:** questions and answers by the users of
  [Server Fault](https://serverfault.com) and
  [Unix & Linux](https://unix.stackexchange.com); Stack Exchange Inc. Individual posts
  are not reproduced, so per-post author links do not apply.
- **Input licence:** the data dump is licensed CC BY-SA 4.0
  (<https://creativecommons.org/licenses/by-sa/4.0/>).
- **Licence of this table:** shared under the same terms, **CC BY-SA 4.0**, with the
  attribution above. It was changed: the posts were tokenised, counted, PMI-weighted
  and reduced by SVD, and the table keeps only nearest corpus words. The repository's
  MIT licence covers the code only, not this file.
