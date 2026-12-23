# Patches

`freefall-planner-experiments.patch` is the `freefall` source for the final build in experiment 4, including two features that `freefall` left out: Priorities mode, and the routine with local reminders. It applies to `freefall` commit `3d7e7dffc61e0cb6ab0e7415f8306c78863d7226`.

```sh
git -C /path/to/freefall switch -c planner-experiments 3d7e7dffc61e0cb6ab0e7415f8306c78863d7226
git -C /path/to/freefall apply "$PWD/freefall-planner-experiments.patch"
```

The old build and reminders v1 were built from earlier uncommitted versions of this source. Only their checksums are recorded here. The general planner changes, without those two features, are in [freefall#115](https://github.com/colonelpanic8/freefall/pull/115).
