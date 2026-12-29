# Changelog

## [0.3.5](https://github.com/svalbard-watch/swi-mapcache-seaice/compare/0.3.4...0.3.5) (2026-12-29)


### Bug Fixes

* **deps:** bump svalbard-watch/swi-cron-base ([#44](https://github.com/svalbard-watch/swi-mapcache-seaice/issues/44)) ([2de95af](https://github.com/svalbard-watch/swi-mapcache-seaice/commit/2de95afa48ff2b991688febf0d6d859dec67d523))

## [0.3.4](https://github.com/svalbard-watch/swi-mapcache-seaice/compare/0.3.3...0.3.4) (2026-12-25)


### Bug Fixes

* report the start and end of each run, after the map server reload ([7007969](https://github.com/svalbard-watch/swi-mapcache-seaice/commit/70079692fd7d8d018a1ad74292f2d978ede6f87e))
* report the start and end of each run, after the map server reload ([5fe1736](https://github.com/svalbard-watch/swi-mapcache-seaice/commit/5fe17363e5afbc71c8c1d1b5fe6a8df0234b4dc9))

## [0.3.3](https://github.com/svalbard-watch/swi-mapcache-seaice/compare/0.3.2...0.3.3) (2026-12-21)


### Bug Fixes

* **docker:** rebuild the image for OS security fixes ([0fee4c1](https://github.com/svalbard-watch/swi-mapcache-seaice/commit/0fee4c18ff909bdf40f0f60cf3a5476265196d94))
* **docker:** rebuild the image for OS security fixes ([d1af765](https://github.com/svalbard-watch/swi-mapcache-seaice/commit/d1af76549de4befca78e0ecb6b16ca981c8bedf8))

## [0.3.2](https://github.com/svalbard-watch/swi-mapcache-seaice/compare/0.3.1...0.3.2) (2026-12-08)


### Bug Fixes

* **docker:** upgrade OS packages in the runtime image ([3224460](https://github.com/svalbard-watch/swi-mapcache-seaice/commit/32244605e1f1e279569e0862978027fbf4fdcbdb))

## [0.3.1](https://github.com/svalbard-watch/swi-mapcache-seaice/compare/0.3.0...0.3.1) (2026-12-07)


### Bug Fixes

* **deps:** bump the minor-and-patch group across 1 directory with 4 updates ([fed5541](https://github.com/svalbard-watch/swi-mapcache-seaice/commit/fed554148231701c77ee55f0fe9ab7dbdae95898))
* **deps:** bump the minor-and-patch group across 1 directory with 4 updates ([f1fcaad](https://github.com/svalbard-watch/swi-mapcache-seaice/commit/f1fcaad027695fec4b8caa4ace9d7a92ac26b4ca))

## [0.3.0](https://github.com/svalbard-watch/swi-mapcache-seaice/compare/0.2.1...0.3.0) (2026-11-21)


### Features

* **docker:** build on swi-cron-base ([01a5532](https://github.com/svalbard-watch/swi-mapcache-seaice/commit/01a55323bb2aa190a034031eb8a490b4a8654355))
* **docker:** build on swi-cron-base ([86e3cd5](https://github.com/svalbard-watch/swi-mapcache-seaice/commit/86e3cd5522071e5235e7b60740c0f6601fac0f42))


### Bug Fixes

* **docker:** remove pip again after copying the builder's packages ([354c1b1](https://github.com/svalbard-watch/swi-mapcache-seaice/commit/354c1b1ed412fcd351dfc6fafb03c7849a81968e))

## [0.2.1](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/compare/0.2.0...0.2.1) (2026-10-26)


### Bug Fixes

* **deps:** Update dependabot.yml with commit message prefixes ([8f284b9](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/commit/8f284b9a8a3dfda691bca674be865200b4ac4d39))

## [0.2.0](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/compare/0.1.0...0.2.0) (2026-10-12)


### Features

* **docker:** run the cron job as an unprivileged user ([824e36e](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/commit/824e36e4c590c59b1b293523c89975d03fd05b4e))
* **docker:** run the cron job as an unprivileged user ([0557cf7](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/commit/0557cf72e6c754b6b00435fbb2eae1049543a8b8))


### Bug Fixes

* **docker:** move to python 3.14.8-slim ([1e464df](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/commit/1e464df93107ad537dc784f89ddb7ffe7335098a))

## [0.1.0](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/compare/0.0.15...0.1.0) (2026-10-11)


### Features

* also publish the sea ice legend as legend.json ([293300f](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/commit/293300fa017a156eed38f4d4ebff6a329b74b692))
* also publish the sea ice legend as legend.json ([8c35b99](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/commit/8c35b998bdc24e7b3a262ba425b8262f7bdc4c81))


### Bug Fixes

* Merge pull request [#15](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/issues/15) from UNIS-Svalbard-Weather-Information/fix-renovate-release-please ([64d5017](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/commit/64d5017522335b0d25596d940e14b255f64117cb))

## [0.0.15](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/compare/0.0.14...0.0.15) (2026-08-29)


### Bug Fixes

* publish images as a same-run job instead of a separate tag trigger ([e351255](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/commit/e351255067387ce233c5cbc714f225e0dd065b71))

## [0.0.14](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/compare/0.0.13...0.0.14) (2026-08-29)


### Bug Fixes

* standardize lint CI ahead of ongoing deployment work ([43b9514](https://github.com/UNIS-Svalbard-Weather-Information/swi-mapcache-seaice/commit/43b9514c8c8abf0109c7f99f39af9ebc755df699))
