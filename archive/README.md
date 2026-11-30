# archive/

Published drafts and revisions of the parts, kept forever: the STEP and STL (and 3MF, renders,
drawings, stress-study outputs) of each part as it was released, one directory per part and
revision. Nothing here is regenerated or overwritten; a new revision gets a new directory.
`build/` is where working output goes and is not committed; only what is published lands here.

Binary and bulky files in this directory (`stl`, `step`, `stp`, `3mf`, `png`, `jpg`, `glb`,
`pdf`, `dxf`, `frd`, `inp`, `npz`, `csv.gz`, `zip`; see `.gitattributes`) are stored in Git LFS.
SVG stays plain text. Files here are licensed CC BY 4.0 (see `LICENSE-CC-BY-4.0.md`).

LFS setup, per `.lfsconfig`:

- **Downloads** (clone, pull) go over anonymous HTTPS from `gitlab.ibcook.com`.
- **Uploads** (push) go over SSH to `gitlab-ssh.home.ibcook.com`, which is reachable only on the
  home LAN or the tailnet. Push from one of those.

After cloning, run `git lfs install` once so the LFS hooks are active.
