# Commit Cruise

**Drive through your year on GitHub.** An animated picture for your profile README, redrawn every day from your real contributions.

![A red coupe drives past a city at dusk, one building for each week of a year of GitHub contributions, with a snowy mountain behind it and a small map of the whole year along the bottom.](examples/busy.svg)

<sub>A made-up year. There is [a real one](#a-real-one) further down.</sub>

- **Every week is a building**, taller the more it held.
- **Every column of windows is a day**, Sunday to Saturday, with more lights on the busier it was.
- **A week off is open country.**
- **The strip along the bottom is the whole year**, and the pin on it shows where the car is.

## Put it on your profile

**1. Add the job.** In your profile repository, [the one named after you](https://docs.github.com/en/account-and-profile/how-tos/profile-customization/managing-your-profile-readme), create the file `.github/workflows/commit-cruise.yml`:

```yaml
name: Commit Cruise
on:
  push:
    paths: [.github/workflows/commit-cruise.yml]  # now, and whenever you change this file
  schedule:
    - cron: "23 4 * * *"                          # every day
  workflow_dispatch:                              # when you press "Run workflow"
permissions:
  contents: write
jobs:
  cruise:
    runs-on: ubuntu-latest
    steps:
      - uses: sahandmusanezhad/commit-cruise@v1
```

**2. Add the picture.** The job runs as soon as you commit the file. Open its run in the **Actions** tab: the summary has the line for your `README.md`, with your name already in it. It looks like this:

```md
[![A drive through YOU's year on GitHub](https://raw.githubusercontent.com/YOU/YOU/commit-cruise/drive.svg)](https://github.com/sahandmusanezhad/commit-cruise)
```

That is all. There is no key to make and nothing to host.

If you like the view, a star helps other people find the road.

## Pick your car

![The same car in nine colours.](examples/colours.svg)

```yaml
      - uses: sahandmusanezhad/commit-cruise@v1
        with:
          car: blue
          hide: stars, followers
```

| Option | What it does | When you leave it out |
|---|---|---|
| `car` | The colour: `red`, `orange`, `yellow`, `green`, `blue`, `purple`, `pink`, `white`, `black`, or any code in quotes, like `"#3FB950"` | `red` |
| `hide` | Leaves facts out, with commas between: `streak`, `pull-requests`, `stars`, `followers`, `languages` | everything is shown |
| `user` | Whose year to draw | the owner of the repository |
| `branch` | The branch the picture is saved on, as `drive.svg` | `commit-cruise` |
| `token` | What it asks GitHub with and saves the picture with | the job's own token |

## A quiet year is a good drive too

![A blue car on a road through open country, with a building here and there, and the mountain in full view.](examples/quiet.svg)

<sub>Made up as well: 101 contributions, and most weeks off.</sub>

## A real one

![A drive through the last year of sahandmusanezhad on GitHub.](https://raw.githubusercontent.com/sahandmusanezhad/commit-cruise/commit-cruise/drive.svg)

<sub>The year of [@sahandmusanezhad](https://github.com/sahandmusanezhad), redrawn every day by [this job](.github/workflows/live.yml).</sub>

## Questions

**Are my private contributions in it?** If your profile shows them (above your calendar: *Contribution settings*, then *Private contributions*), they are counted here too. The number of pull requests is left out then, because the job can see only the public ones.

**Does it add to my contributions?** No. GitHub's own bot saves the picture on a branch of its own, and that branch never has more than one commit.

**Does it get along with my other tools?** Yes. If you point `branch` at a branch that something else uses, the files already there stay.

**What does the job do with `contents: write`?** It saves the picture, and nothing else. The code is [under a thousand lines of Python](cruise) without a single dependency. If you like, use a commit's full hash in place of `v1`.

**The picture stopped changing.** GitHub pauses daily jobs in a public repository after 60 days without activity. Open the job in the **Actions** tab and press **Enable workflow**.

**What about people who prefer less motion?** They get the same picture, complete and standing still.

## On your own computer

Python 3.9 or later is all it needs.

```bash
git clone https://github.com/sahandmusanezhad/commit-cruise
cd commit-cruise
python3 -m cruise --demo --car purple --out drive.svg
```

`python3 -m unittest` runs the tests, and `python3 examples/draw.py` draws the pictures on this page again after a change. Ideas and pull requests are welcome.

## Thanks

The letters are outlines of [Big Shoulders](https://github.com/xotypeco/big_shoulders) and [Barlow Condensed](https://github.com/jpt/barlow), both under the SIL Open Font License ([licenses](licenses)). The mountain is Mount Sahand, in the north-west of Iran. The rest is under the [MIT License](LICENSE).
