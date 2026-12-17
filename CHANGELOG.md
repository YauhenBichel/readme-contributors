# Changelog

Notable changes to this Action. Releases are listed in
[RELEASE.md](./RELEASE.md) and on the
[releases page](https://github.com/YauhenBichel/readme-contributors/releases).

## Unreleased

### Added

- The reusable wall takes a `runs-on` input (default `ubuntu-latest`), so a
  caller can run it on its own runners. The default-branch lookup now uses
  Python's standard library instead of the gh CLI, which those runner images
  may not carry.
- `caption: auto` can name recent work (#64). The model gets the titles of the
  last five merged pull requests by people, taken from the pull request pages
  the Action already reads (no new API calls). A line that quotes a title that
  is not one of them is dropped. Without a key, the stdlib line adds the first
  specific word of the newest title: `12 people on demo; latest work: caption.`

### Fixed

- `caption: auto` is predictable when the model misses (#66). A caption that
  names a login (`@name`, `github.com/name`) or a full name that is not on the
  wall is dropped, both from the model and when reusing the README's line. With
  no model key, a failed call, or a dropped line, the Action writes a short
  stdlib line such as `12 people on readme-contributors.` instead of leaving the
  wall blank. A pinned `caption` still wins, and who is on the wall does not
  change.
