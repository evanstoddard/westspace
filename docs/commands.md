# Commands

Global options, given before the command:

| Option | Purpose |
|--------|---------|
| `-C, --workspace PATH` | Workspace directory. Default: search upward from the current directory for `westspace.yml`. |
| `-v, --verbose` | More output. Repeatable. |
| `--version` | Print version and exit. |

Environment variables:

| Variable | Purpose |
|----------|---------|
| `WESTSPACE_CACHE` | Default for `--cache` (see `init`). |
| `WESTSPACE_TOOLS_DIR` | Install every tool under this directory instead of `$HOME`: `bin/nrfutil`, `nrfutil/` (exported as `NRFUTIL_HOME`), `ncs/` (NCS toolchains), and `zephyr-sdk/` (Zephyr SDKs; the one matching zephyr's `SDK_VERSION` is exported as `ZEPHYR_SDK_INSTALL_DIR`). Use it for images run under a different `$HOME` or user, such as GitHub Actions container jobs. |

For how `TARGET[:CONFIG]` resolves, see "Targets and configs" in
[configuration.md](configuration.md).

## create

    westspace create NAME [--here] [--template-repo URL] [--template-ref REF]

Clones the template into `./NAME`, removes the cloned `.git`, and runs
`git init`. It makes no commit and does not run west.

- `--here`: scaffold into the current directory, which must be empty.
- `--template-repo`: default `https://github.com/evanstoddard/zephyr_template`.
- `--template-ref`: tag or branch. Default: the latest GitHub release, or the
  default branch if there are no releases.

## init

    westspace init [--force] [--cache DIR]

Brings an existing workspace to a buildable state.

Vanilla: create `.venv`, `pip install west`, `west init`, `west update`,
`west packages pip --install`, `west sdk install`.

NCS: ensure `nrfutil` and its `device`, `sdk-manager`, and `toolchain-manager`
plugins, run `nrfutil toolchain-manager install`, then `west init` and
`west update` through `nrfutil toolchain-manager launch`.

`west init` is skipped when `.west/` already exists. `--force` removes `.west/`
first. The other steps always run, so `init` is safe to repeat.

`--cache DIR` passes `--path-cache DIR` to `west update`, so projects are
cloned from `DIR` (for example one made by `seed`) and only revisions missing
from it are fetched. It defaults to `$WESTSPACE_CACHE`, and `update` and
`build` accept it too.

## toolchain

    westspace toolchain [CONFIG]

Installs the toolchain only, with no `west init` or `west update`.

NCS: `nrfutil`, its plugins, and `nrfutil toolchain-manager install` for
`ncs.version`. No manifest is needed.

Vanilla: `west packages pip --install` and `west sdk install` in an existing
workspace, because the SDK version comes from the checked-out zephyr. A
directory made by `seed` qualifies, so an image can run
`westspace seed DIR` and then `westspace -C DIR toolchain`.

- `CONFIG`: a `westspace.yml` to read directly, with no workspace around it
  (for example in a Docker build that copies or mounts only that file). NCS
  only. It cannot be combined with `-C`.
- Without `CONFIG`: uses the workspace's `westspace.yml`.

## seed

    westspace seed DIR

Populates `DIR` with every project in the manifest, for use as
`west update --path-cache DIR`. Only `westspace.yml` and the manifest file are
copied into `DIR`, then `west init` and `west update` run there. The source
workspace needs nothing else, so in a Docker build it can be a directory holding
just those two files.

- `DIR` is created if missing. If it was seeded before, re-running refreshes it.
  Any other non-empty directory is refused.
- NCS: the toolchain must already be installed (`westspace toolchain`).
  Vanilla: creates a `.venv` with `west` inside `DIR`; install the SDK
  afterwards with `westspace -C DIR toolchain`.
- Manifests that import other files from their own repository are not
  supported, since only the manifest file is copied.

## update

    westspace update [--cache DIR]

Runs `west update` only, with `--cache` as for `init`. It refuses if `.west/config` records a different
manifest than `westspace.yml` now selects (for example after toggling `ncs`);
run `westspace init --force` in that case.

## build

    westspace build [TARGET[:CONFIG]] [--pristine[={always,auto,never}]]
                    [--board BOARD] [--no-auto-init] [--cache DIR]
                    [-- CMAKE_ARGS]

Runs `west build` for the resolved target and config, assembling the board,
`--sysbuild`, `-d <build_dir>`, `-S` snippets, `EXTRA_DTC_OVERLAY_FILE`,
`EXTRA_CONF_FILE`, `cmake_args`, and `west_args` from `westspace.yml`.

- `--pristine` with no value means `auto`.
- `--board` overrides the target's board.
- Anything after `--` goes to CMake.
- If `.west/` is missing, `init` runs first unless `--no-auto-init` is given.
  `--cache` is used for that `init`.

## flash

    westspace flash [TARGET[:CONFIG]] [-- FLASH_ARGS]

Runs `west flash -d <build_dir>` for the resolved target and config. Anything
after `--` goes to `west flash`, for example `-- --runner jlink --dev-id 1`. It
errors when the build directory has no `CMakeCache.txt`.

## clean

    westspace clean [TARGET[:CONFIG]] [--all] [--yes]

Without `--all`: removes the build directory for the named target and config, or
for every target and config if none is named.

With `--all`: also removes `.west/`, the `.venv`, and every fetched west project
(`zephyr/`, `modules/`, and so on, or under a `path-prefix` such as `deps/`, along
with the directories that leaves empty). Source files and `westspace.yml` are kept.
It prompts unless `--yes`, and requires `--yes` when stdin is not a terminal.

## launch

    westspace launch [-- COMMAND]

Opens a shell, or runs `COMMAND`, with the toolchain environment active.

Vanilla: the `.venv` is first on `PATH`, with `VIRTUAL_ENV` and `ZEPHYR_BASE`
set.

NCS: runs through `nrfutil toolchain-manager launch --shell`, or
`nrfutil toolchain-manager launch -- COMMAND`, with `ZEPHYR_BASE` set.

`ZEPHYR_BASE` is where west put zephyr: `zephyr.base` from `.west/config`, else
`west list zephyr`, so a manifest that imports it under `deps/` works.

## list

    westspace list [--json]

Prints the targets and configs from `westspace.yml`, marking the default target
and each default config. `--json` emits the same information for scripts, plus
any `x-` extension keys (see [configuration](configuration.md#extension-keys)).
Each target's `configs` maps the config name to that config's `x-` keys.
