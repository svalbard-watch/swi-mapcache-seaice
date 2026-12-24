# Sea Ice Map Caching Container

This container is designed to fetch the latest sea ice chart from the Norwegian Meteorological Institute ([cryo.met.no](https://cryo.met.no/en/latest-ice-charts)).

---

## Environment Variables

To establish a connection with Deegree3 and control container behavior, the following environment variables can be configured:

| Variable                            | Description                                                                                     |
|-------------------------------------|-------------------------------------------------------------------------------------------------|
| `SWI-SEAICE-LAYER-FILE-NAME`        | Name of the output shapefile (default: `latest`)                                                |
| `SWI-SEAICE-LAYER-LEGEND-FILE-NAME` | Name of the output legend file (default: `/metadata/met_icechart/legend.html`). A JSON legend is also written next to it, with the extension replaced by `.json` |
| `SWI_SEAICE_MONITORING_ENDPOINT`    | The job's URL at a monitoring service, see [Monitoring](#monitoring). Unset: nothing is reported |
| `DOCKER_CRON`                       | If set, the container will run the script once and then wait for manual commands (e.g., `run-cron`) |
| `SWI_CRON_MAX_SECONDS`              | Longest acceptable run. With `DOCKER_CRON`, the container turns unhealthy when a run lasts longer; `0` or unset turns any overlapping start unhealthy. See [swi-cron-base](https://github.com/svalbard-watch/swi-cron-base) |

---

## Monitoring

With `SWI_SEAICE_MONITORING_ENDPOINT` set, the job reports its start and how it ended. The calls depend on the URL:

| Service | URL | Start | Success | Failure |
|---|---|---|---|---|
| Cronitor (now Monitor.io) | `https://cronitor.link/p/<key>/<job>` | `?state=run` | `?state=complete` | `?state=fail&message=...` |
| OneUptime | `https://<host>/heartbeat/<key>` | `/start` | the URL itself | `/fail`, with the error as the body |
| any other | any | no call | the URL itself | no call |

The OneUptime calls match its Cron Job monitor ([OneUptime#12127](https://github.com/OneUptime/oneuptime/pull/12127)). A version without it knows only the URL itself, so a start or a failure gets a 404 there, and the missing success raises the alert.

A run succeeds when the published chart is the latest one due. Charts come out on weekdays at 15:00 UTC, so from then on a run that still finds an older chart publishes it and reports a failure. The next run with the new chart reports a success. Schedule a run after the chart is normally out, and expect an alert on a weekday without a chart, such as a public holiday.

A call has a timeout of 10 seconds. If the monitoring service is down, the job still runs and publishes its data.

---

## Output

The generated shapefile will be saved in `/swi/export`. Ensure this directory is mapped to the corresponding storage location on MapProxy.

---

## Usage

At the end of the execution, the file `/swi/export/reload.trigger` will be touch to trigger the reload of MapProxy and the update of the input files.

### Default Mode
Run the container once and exit after processing:
```bash
docker run -it --rm \
  -v ./tests/metadata:/swi/metadata \
  -v ./tests/data/latest_seaice:/swi/export/latest_seaice \
  swi-test-seaice
```

### Interactive Mode (with `DOCKER_CRON`)
Run the container, process the data once, and keep it open for manual re-runs with `run-cron`. The image is built on [swi-cron-base](https://github.com/svalbard-watch/swi-cron-base): only one run is active at a time, and a start while a run is active is skipped and reported by the container healthcheck:
```bash
docker run -it --rm \
  -e DOCKER_CRON=1 \
  -v ./tests/metadata:/swi/metadata \
  -v ./tests/data/latest_seaice:/swi/export/latest_seaice \
  swi-test-seaice
```
- After the initial run, trigger the script again with `docker exec <container> run-cron`.
