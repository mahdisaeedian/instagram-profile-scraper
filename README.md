# Instagram profile scraper

**Author:** [Mahdi Saeedian](https://github.com/mahdisaeedian)

Two small tools for market research on Instagram shops:

1. `id_finder.py` searches Google for Instagram pages that match your keywords and collects their usernames.
2. `instagram_profiles.py` opens each public profile in a real Chrome window and records page name, followers, following, number of posts and bio, flags pages that look like clothing shops, and notes the suggested accounts.

`instagram_profiles.py` signs in with an Instagram account that you provide, then reads public profile pages. Automated visits can get an account suspended, so do not use one you care about.

## What is in this repository

| Script | What it does | Reads | Writes |
|---|---|---|---|
| `csv_to_excel.py` | Splits comma-separated cells of a CSV into columns and saves it as Excel. | `data/test.csv` | `output/output.xlsx` |
| `id_finder.py` | Searches Google for Instagram pages that match a list of keywords and saves the usernames it finds. The default keywords are Persian terms for formal-wear shops; replace them with your own. | see script | `output/instagram_usernames_from_google.xlsx` |
| `instagram_profiles.py` | Opens each public profile in Chrome (Selenium) and records page name, followers, following, posts and bio, flags pages that look like clothing shops, and notes suggested accounts. | `data/igid.xlsx` | `output/instagram_test_results.xlsx`, `output/instagram_results.xlsx` |

`data/` is where you put input files and `output/` is where results go. Neither folder's contents are uploaded to GitHub.

## Requirements

- Python 3.10 or newer
- Install the packages: `pip install -r requirements.txt`
- Google Chrome (Selenium Manager downloads the matching driver automatically)
- For `instagram_profiles.py`, your Instagram login as environment variables. The script does not store them:
  `export INSTAGRAM_USERNAME='your username'` and `export INSTAGRAM_PASSWORD='your password'`

## Input data and where to get it

- Usernames: run `id_finder.py` with your own keywords, or write a list yourself in `data/igid.xlsx` with a column called `page id` (see `samples/input_igid.csv`).
- The clothing check uses the keyword list near the top of `instagram_profiles.py`; edit it for other markets.

## How to run

```bash
python id_finder.py                  # output/instagram_usernames_from_google.xlsx
python instagram_profiles.py         # output/instagram_results.xlsx
```

## Sample input and output

The `samples/` folder shows what the files look like:

- `samples/input_igid.csv`: the list of usernames to visit (made-up accounts)
- `samples/output_instagram_results.csv`: what the results file looks like (made-up values)

## Notes

- Instagram limits automated visits. Keep runs small, leave the built-in random delays in place, and follow Instagram's terms.
- The samples use made-up accounts.

## Licence

MIT. See `LICENSE`.
