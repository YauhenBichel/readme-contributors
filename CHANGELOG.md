# Changelog

Notable changes to this Action. Releases are listed in
[RELEASE.md](./RELEASE.md) and on the
[releases page](https://github.com/YauhenBichel/readme-contributors/releases).

## Unreleased

### Fixed

- `caption: auto` is predictable when the model misses (#66). A caption that
  names a login (`@name`, `github.com/name`) or a full name that is not on the
  wall is dropped, both from the model and when reusing the README's line. With
  no model key, a failed call, or a dropped line, the Action writes a short
  stdlib line such as `12 people on readme-contributors.` instead of leaving the
  wall blank. A pinned `caption` still wins, and who is on the wall does not
  change.
