# Deployment

How to put My Janma Patrika online with a shareable link. The setup is one web service. There is no database, no login and no secret key.

## What gets deployed

| Item | Detail |
|---|---|
| Service | One Docker container built from `backend/Dockerfile` |
| Serves | The web interface at `/` and the calculation API at `/v1` |
| Stores | Nothing. Birth details stay in each visitor's browser |
| Health check | `/v1/health` |
| Settings | `JYOTISHA_RATE_LIMIT_PER_MIN`, optional, default 40. `JYOTISHA_GOATCOUNTER_CODE`, optional, switches on visit counting |

## Option A. Render (recommended, about 10 minutes)

The repository contains `render.yaml`, which tells Render how to build and run the service.

1. Push the latest code to GitHub (see the README).
2. Go to render.com and sign in with your GitHub account.
3. Click New, then Blueprint.
4. Choose the `my-janma-patrika` repository. If it is not listed, click Configure account and allow Render to see it.
5. Render reads `render.yaml` and shows one service named `my-janma-patrika`. Click Apply.
6. Wait for the first build. It takes several minutes.
7. Open the address Render shows, which looks like `https://my-janma-patrika.onrender.com`. That is the shareable link.

Every later `git push` redeploys automatically.

### Free plan behaviour

The free plan stops the service after a period with no visitors and starts it again on the next visit, which makes that first page load slow. A paid plan keeps it running. Check the Render pricing page for current terms.

## Option B. Any Docker host

```
docker build -t my-janma-patrika backend
docker run -p 8000:8000 my-janma-patrika
```

Put it behind HTTPS. The container listens on the port in the `PORT` variable, or 8000.

## After deploying, check these

1. `https://YOUR-ADDRESS/v1/health` returns `{"status":"ok"}`.
2. The landing page loads with the heading Your Vedic birth chart, understood in depth.
3. Create a chart for a birth you know and compare Rashi, Nakshatra, Pada and Lagna.
4. Open the page on a phone.
5. Ask a question and download the Kundli PDF.
6. Open Privacy and terms from the footer.

## Operating it

| Task | How |
|---|---|
| View logs | Render dashboard, the service, Logs |
| Update | `git push`. Render rebuilds and switches over |
| Roll back | Render dashboard, the service, Events, pick an earlier deploy, Rollback |
| Change a setting | Render dashboard, the service, Environment |
| Take it offline | Render dashboard, the service, Settings, Suspend |

## Built in protections

| Protection | Detail |
|---|---|
| Rate limit | 40 chart, question or PDF requests per minute per visitor address, 240 for light requests. Returns 429 |
| Security headers | Content Security Policy limited to this site, no framing, no referrer, no content sniffing |
| No caching of results | Every `/v1` response is sent with `Cache-Control: no-store` |
| No access log | The server is started with access logging off |
| No cross site access | No CORS headers are sent, so other websites cannot call the API from a browser |
| Non root container | The service runs as an unprivileged user |

## Limits to know before sharing the link widely

1. The rate limit is held in memory in one process. It resets on restart and does not span several instances.
2. There is no login, so anyone with the link can use it. That is intended for a public tool with no stored data.
3. The readings have not been reviewed by a practicing astrologer and the interface says so. Keep that notice in place.
4. The source code must stay available under AGPL 3. The footer links to it.
5. The Docker image has been written but confirm the first build log on your host.

## Optional visit counting with GoatCounter

1. Create a free account at goatcounter.com and choose a code. Your dashboard is then `CODE.goatcounter.com`.
2. In Render, open the service, then Environment, then Add Environment Variable.
3. Key `JYOTISHA_GOATCOUNTER_CODE`. Value is the code only, without `.goatcounter.com`.
4. Save. Render redeploys in a few minutes and counting starts.

To switch counting off, delete the variable. Only fixed screen and event names are sent. See `PRIVACY.md`.

## Reviewing a change before it goes live

Render builds the `main` branch only. Work pushed to any other branch is not deployed.

1. Push the change to a branch, for example `audit-improvements`.
2. Review it on GitHub or run it locally.
3. Merge the branch into `main`. Render deploys within about 10 minutes.
4. Open `/v1/health` on the live site and create one chart.

The canonical repository is `supriyarajeev/my-janma-patrika`. If Render shows an older repository name under Settings, reconnect it to this one.
