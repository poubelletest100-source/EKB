EKB_rpc current production snapshot packager

1. Extract BOTH files into:
   C:\Users\amine\Documents\EURLEX-1008\ekb rpc

2. From CMD in that directory, run:
   create_ekb_rpc_current_production_snapshot.cmd

The packager verifies the certified current production hashes before creating the ZIP.
It excludes .git, virtualenvs, secrets, bulk runtime corpora, and large Stage3/Stage4 worktrees.
