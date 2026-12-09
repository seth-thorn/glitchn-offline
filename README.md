# Glitch'n offline

The whole [glitchn.net](https://www.glitchn.net/) site in one file: every circuit lesson, video, photo and chip map, in English and Spanish. Open it with [Kiwix](https://www.kiwix.org/), a free app for offline websites, and Glitch'n works with no internet.

**[Download glitchn.zim](https://github.com/seth-thorn/glitchn-offline/releases/latest/download/glitchn.zim)** (about 200 MB)

How to use it on a tablet, a laptop or a classroom hotspot: [glitchn.net/offline](https://www.glitchn.net/offline/)

## How the file is made

Every day, GitHub checks whether glitchn.net has changed. If it has, it downloads the site, checks every file against the list the site publishes ([offline-files.txt](https://www.glitchn.net/offline-files.txt)), builds `glitchn.zim` and posts it as the newest [release](https://github.com/seth-thorn/glitchn-offline/releases). To rebuild right away, open the **Actions** tab, choose **Build glitchn.zim** and click **Run workflow**.

- `build/fetch-site.py` downloads the live site into `_site/`.
- `build/build-zim.py` makes the offline copy and packs it into `glitchn.zim`. It swaps Google Fonts for the copies in `build/fonts/` and leaves out what only works online: the Glitch'n radio, the Vimeo video and the download page.

To build it on your own computer:

```
pip install libzim
python3 build/fetch-site.py
python3 build/build-zim.py
kiwix-serve --port 8080 glitchn.zim    # then open http://localhost:8080
```

The fonts in `build/fonts/` (Manrope, Archivo, Atkinson Hyperlegible, IBM Plex Mono, Arimo) are under the SIL Open Font License.

Glitch'n is a project of the School of Games, Arts, Media and Engineering at Arizona State University, supported by the U.S. National Science Foundation under Award No. 2432637.
