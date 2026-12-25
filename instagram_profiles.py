from selenium import webdriver
from selenium.webdriver.safari.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import pandas as pd
import logging
import random
import re
import os
import sys

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("selenium_log.txt", encoding='utf-8'),
        logging.StreamHandler()
    ]
)


class InstagramBlockedError(Exception):
    """Custom exception for Instagram blocking"""
    pass


def check_environment():
    """Check Python environment and dependencies"""
    logging.info(f"Python version: {sys.version}")
    try:
        import selenium
        logging.info(f"Selenium version: {selenium.__version__}")
    except ImportError:
        logging.error("Selenium not installed. Run: pip install selenium")
        print("❌ Error: Selenium not installed. Run: pip install selenium")
        sys.exit(1)
    try:
        import pandas
        logging.info(f"Pandas version: {pandas.__version__}")
    except ImportError:
        logging.error("Pandas not installed. Run: pip install pandas")
        print("❌ Error: Pandas not installed. Run: pip install pandas")
        sys.exit(1)


def is_clothing_related(bio):
    """Check if bio indicates a clothing-related page and return matching keywords"""
    clothing_keywords = [
        "مد", "لباس", "پوشاک", "بوتیک", "fashion", "clothing", "boutique",
        "طراح مد", "apparel", "streetwear", "knitwear", "loungewear", "outerwear"
    ]
    if not bio or bio == "No bio available":
        return False, []
    bio_lower = bio.lower()
    matched_keywords = [keyword for keyword in clothing_keywords if keyword in bio_lower]
    return bool(matched_keywords), matched_keywords


def scrape_instagram_profile(driver, username, first_attempt=False):
    """Scrape Instagram profile data using Selenium"""
    logging.info(f"Scraping profile: {username}")
    driver.get(f"https://www.instagram.com/{username}/")

    # Wait for page to load and scroll to ensure stats load
    try:
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.TAG_NAME, "title"))
        )
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(2)
    except Exception as e:
        logging.error(f"Timeout loading profile {username}: {e}")
        return {"username": username, "page_name": "", "followers": "", "following": "", "posts": "",
                "bio": f"Timeout error: {e}", "last_post_date": "", "is_clothing": False, "keywords": [],
                "posts_num": 0, "followers_num": 0}

    # Check for session block
    if "accounts/login" in driver.current_url:
        logging.error(f"Session blocked for {username} (redirected to login)")
        if first_attempt:
            raise InstagramBlockedError("Instagram blocked on first profile attempt")
        return {"username": username, "page_name": "", "followers": "", "following": "", "posts": "",
                "bio": "Session blocked", "last_post_date": "", "is_clothing": False, "keywords": [], "posts_num": 0,
                "followers_num": 0}

    # Save page source for debugging
    debug_dir = "debug_responses"
    os.makedirs(debug_dir, exist_ok=True)
    with open(f"{debug_dir}/{username}_response.html", "w", encoding="utf-8") as f:
        f.write(driver.page_source[:5000])

    # Check for private account
    private_indicators = [
        driver.find_elements(By.XPATH, "//h2[contains(text(), 'This Account is Private')]"),
        driver.find_elements(By.CSS_SELECTOR, "div[class*='private']")
    ]
    if any(indicator for indicator in private_indicators if indicator):
        logging.warning(f"Private account detected for {username}")
        page_name = ""
        try:
            title = driver.find_element(By.TAG_NAME, "title").get_attribute("innerHTML")
            if " (@" in title:
                page_name = title.split(" (@")[0]
            elif "•" in title:
                page_name = title.split("•")[0].strip()
        except:
            pass
        return {
            "username": username,
            "page_name": page_name or "Private Account",
            "followers": "Private",
            "following": "Private",
            "posts": "Private",
            "bio": "This account is private",
            "last_post_date": "",
            "is_clothing": False,
            "keywords": [],
            "posts_num": 0,
            "followers_num": 0
        }

    # Extract profile data
    page_name = ""
    followers = ""
    following = ""
    posts = ""
    bio = ""
    last_post_date = ""

    try:
        title = driver.find_element(By.TAG_NAME, "title").get_attribute("innerHTML")
        if " (@" in title:
            page_name = title.split(" (@")[0]
        elif "•" in title:
            page_name = title.split("•")[0].strip()
    except:
        logging.debug(f"No title found for {username}")

    try:
        stat_items = driver.find_elements(By.CSS_SELECTOR,
                                          "section[class*='xc3tme8'] ul[class*='x78zum5'] li[class*='xl565be']")
        for item in stat_items:
            text = item.text.strip().lower()
            if "posts" in text:
                span = item.find_element(By.CSS_SELECTOR, "span[class*='html-span'][class*='xdj266r']")
                posts = span.text.strip().replace(",", "")
            elif "followers" in text:
                span = item.find_element(By.CSS_SELECTOR, "span[class*='x5n08af'][title]")
                followers = span.get_attribute("title").strip().replace(",", "") or item.text.replace("followers",
                                                                                                      "").strip()
            elif "following" in text:
                span = item.find_element(By.CSS_SELECTOR, "span[class*='html-span'][class*='xdj266r']")
                following = span.text.strip().replace(",", "")
    except Exception as e:
        logging.debug(f"Error extracting stats for {username}: {e}")
        try:
            meta_description = driver.find_element(By.CSS_SELECTOR, "meta[name='description']")
            content = meta_description.get_attribute("content")
            follower_match = re.search(r'(\d{1,3}(?:,\d{3})*|\d+(?:\.\d+)?[KMB]?)\s*(?:Followers|followers)', content,
                                       re.I)
            following_match = re.search(r'(\d{1,3}(?:,\d{3})*|\d+(?:\.\d+)?[KMB]?)\s*(?:Following|following)', content,
                                        re.I)
            posts_match = re.search(r'(\d{1,3}(?:,\d{3})*|\d+(?:\.\d+)?[KMB]?)\s*(?:Posts|posts)', content, re.I)
            if follower_match:
                followers = follower_match.group(1).replace(",", "")
            if following_match:
                following = following_match.group(1).replace(",", "")
            if posts_match:
                posts = posts_match.group(1).replace(",", "")
        except:
            logging.debug(f"Meta description fallback failed for {username}")

    try:
        bio_element = driver.find_element(By.CSS_SELECTOR,
                                          "section[class*='xc3tme8'] span[class*='_ap3a'][class*='_aaco']")
        bio = bio_element.text.strip()
        try:
            more_button = driver.find_element(By.CSS_SELECTOR,
                                              "span[class*='x1lliihq'][class*='x1roi4f4'][class*='x1yc453h']")
            more_button.click()
            time.sleep(1)
            bio_element = driver.find_element(By.CSS_SELECTOR,
                                              "section[class*='xc3tme8'] span[class*='_ap3a'][class*='_aaco']")
            bio = bio_element.text.strip()
        except:
            logging.debug("No 'more' button for bio or click failed")
    except:
        logging.debug(f"No bio found for {username}")

    # Check clothing relevance and keywords
    is_clothing, keywords = is_clothing_related(bio)

    # Convert posts and followers to integers for filtering
    try:
        posts_num = int(posts.replace("K", "000").replace("M", "000000").replace("B", "000000000"))
    except:
        posts_num = 0
    try:
        followers_num = int(followers.replace("K", "000").replace("M", "000000").replace("B", "000000000"))
    except:
        followers_num = 0

    if page_name or followers or following or posts or bio:
        logging.info(f"✅ Successfully extracted data for {username}")
        return {
            "username": username,
            "page_name": page_name or "Unknown",
            "followers": followers or "Unknown",
            "following": following or "Unknown",
            "posts": posts or "Unknown",
            "bio": bio or "No bio available",
            "last_post_date": last_post_date,
            "is_clothing": is_clothing,
            "keywords": keywords,
            "posts_num": posts_num,
            "followers_num": followers_num
        }

    logging.error(f"No usable data found for {username}")
    return {"username": username, "page_name": "", "followers": "", "following": "", "posts": "",
            "bio": "No data found", "last_post_date": "", "is_clothing": False, "keywords": [], "posts_num": 0,
            "followers_num": 0}


def search_instagram_ids(driver, keywords, max_ids):
    """Search Instagram for clothing-related page IDs"""
    search_keywords = keywords + ["suggested accounts"]
    collected_ids = set()

    for keyword in search_keywords:
        if len(collected_ids) >= max_ids:
            break
        logging.info(f"Searching Instagram for keyword: {keyword}")
        try:
            # Navigate to search
            driver.get("https://www.instagram.com/explore/")
            time.sleep(random.uniform(3, 5))
            search_bar = WebDriverWait(driver, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "input[placeholder*='Search']"))
            )
            search_bar.clear()
            search_bar.send_keys(keyword)
            time.sleep(random.uniform(2, 4))
            search_bar.submit()
            time.sleep(random.uniform(3, 5))

            # Scroll to load more results
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(random.uniform(2, 4))

            # Collect profile links
            profile_links = driver.find_elements(By.CSS_SELECTOR, "a[href*='/']")
            for link in profile_links:
                href = link.get_attribute("href")
                if "/explore/" not in href and href.startswith("https://www.instagram.com/"):
                    username = href.strip("/").split("/")[-1]
                    if username and username not in collected_ids:
                        collected_ids.add(username)
                        if len(collected_ids) >= max_ids:
                            break
        except Exception as e:
            logging.error(f"Error during Instagram search for {keyword}: {e}")

    return list(collected_ids)


def save_batch_results(results, batch_number):
    """Save a batch of 100 results to an Excel file"""
    df = pd.DataFrame(results)
    df = df[["num", "username", "page_name", "keywords"]]
    df.columns = ["number", "id", "page_name", "which_keywords"]
    output_file = f"clothing_ids_{batch_number}.xlsx"
    df.to_excel(output_file, index=False)
    logging.info(f"Saved batch {batch_number} to {output_file}")
    print(f"📊 Saved batch {batch_number} to {output_file}")


def main():
    """Main function to scrape and collect clothing-related Instagram IDs"""
    # Check environment
    check_environment()

    # Login details come from the environment and are never stored in the code
    login_name = os.environ.get("INSTAGRAM_USERNAME")
    login_password = os.environ.get("INSTAGRAM_PASSWORD")
    if not login_name or not login_password:
        print("Set INSTAGRAM_USERNAME and INSTAGRAM_PASSWORD before running. See README.")
        sys.exit(1)

    # Initialize Safari driver
    try:
        options = Options()
        driver = webdriver.Safari(options=options)
        logging.info("Safari WebDriver initialized successfully")
    except Exception as e:
        logging.error(f"Failed to initialize Safari WebDriver: {e}")
        print(f"❌ Error: Failed to initialize Safari WebDriver: {e}")
        print("Ensure 'Allow Remote Automation' is enabled in Safari (Develop > Allow Remote Automation)")
        sys.exit(1)

    try:
        # Get desired number of IDs
        print("📋 Enter the number of clothing-related Instagram page IDs to collect (e.g., 10000):")
        try:
            max_ids = int(input().strip())
        except ValueError:
            print("❌ Invalid input. Using default of 10000.")
            max_ids = 10000

        # Login
        logging.info("Starting Instagram login with Selenium...")
        print("⚠️  WARNING: Using your account for scraping may risk suspension!")
        print("⚠️  Use at your own risk. Consider using a secondary account.")
        print("\n🔑 Attempting to login...")

        try:
            driver.get("https://www.instagram.com/accounts/login/?hl=en")
            WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.NAME, "username")))
            logging.info("Login page loaded successfully")
        except Exception as e:
            logging.error(f"Failed to load Instagram login page: {e}")
            print(f"❌ Error: Failed to load Instagram login page: {e}")
            return

        try:
            driver.find_element(By.NAME, "username").send_keys(login_name)
            driver.find_element(By.NAME, "password").send_keys(login_password)
            driver.find_element(By.XPATH, "//button[@type='submit']").click()
            time.sleep(5)

            # Check for 2FA
            try:
                two_factor_input = WebDriverWait(driver, 5).until(
                    EC.presence_of_element_located((By.NAME, "verificationCode"))
                )
                print("🔐 2FA code required. Please enter the 6-digit code sent to your phone/email/authenticator:")
                two_factor_code = input("Enter 2FA code: ").strip()
                two_factor_input.send_keys(two_factor_code)
                driver.find_element(By.XPATH, "//button[contains(text(), 'Confirm')]").click()
                time.sleep(5)
            except:
                logging.debug("No 2FA prompt detected")

            # Check for CAPTCHA
            try:
                captcha = driver.find_element(By.CSS_SELECTOR, "div[class*='captcha'], iframe[class*='captcha']")
                if captcha:
                    print("🚨 CAPTCHA detected. Please solve the CAPTCHA in the browser and press Enter when done.")
                    input("Press Enter after solving CAPTCHA...")
                    time.sleep(3)
            except:
                logging.debug("No CAPTCHA detected")

            # Verify login
            if "accounts/login" in driver.current_url:
                logging.error("Login failed, check credentials, 2FA, CAPTCHA, or account status")
                print("❌ Login failed. Please check credentials, 2FA, CAPTCHA, or account status.")
                return
            logging.info("✅ Login successful!")
            print("✅ Login successful!")
        except Exception as e:
            logging.error(f"Login error: {e}")
            print(f"❌ Login error: {e}")
            return

        # Initialize results
        results = []
        successful_scrapes = 0
        clothing_pages = 0
        batch_number = 1
        first_attempt = True

        # Load initial usernames from igid.xlsx if exists
        initial_usernames = []
        try:
            logging.info("Loading usernames from igid.xlsx")
            df_input = pd.read_excel("data/igid.xlsx")
            if "page id" in df_input.columns:
                initial_usernames = df_input["page id"].dropna().astype(str).tolist()
                logging.info(f"Loaded {len(initial_usernames)} usernames from igid.xlsx")
            else:
                logging.info("No 'page id' column in igid.xlsx, starting with empty username list")
        except FileNotFoundError:
            logging.info("igid.xlsx not found, starting with empty username list")
            initial_usernames = []
        except Exception as e:
            logging.error(f"Error loading igid.xlsx: {e}")
            print(f"❌ Error loading igid.xlsx: {e}")
            initial_usernames = []

        # Define search keywords
        search_keywords = ["مد", "لباس", "پوشاک", "بوتیک", "fashion", "clothing", "boutique", "طراح مد"]

        # Collect usernames
        usernames = initial_usernames.copy()
        processed_usernames = set()

        while len([r for r in results if r["is_clothing"]]) < max_ids:
            if not usernames:
                logging.info("Exhausted usernames, searching Instagram for more IDs")
                new_ids = search_instagram_ids(driver, search_keywords,
                                               max_ids - len([r for r in results if r["is_clothing"]]))
                usernames.extend([uid for uid in new_ids if uid not in processed_usernames])
                logging.info(f"Collected {len(new_ids)} new usernames from Instagram search")

            # Scrape first 5 profiles for test
            test_results = []
            test_usernames = usernames[:5]
            for idx, username in enumerate(test_usernames, start=1):
                if username in processed_usernames:
                    continue
                print(f"\n{idx}/{min(5, len(test_usernames))}. Processing: {username}")
                try:
                    result = scrape_instagram_profile(driver, username, first_attempt)
                    first_attempt = False
                    result["num"] = len([r for r in results if r["is_clothing"]]) + len(
                        [r for r in test_results if r["is_clothing"]]) + 1
                    processed_usernames.add(username)
                    if result["is_clothing"] and result["posts_num"] >= 10 and result["followers_num"] >= 5000:
                        test_results.append(result)
                        clothing_pages += 1
                        print(
                            f"   ✅ Success: {result['page_name']} | {result['followers']} followers | Clothing-related | Keywords: {', '.join(result['keywords'])}")
                    else:
                        print(
                            f"   ❌ Skipped: {result['page_name']} | {result['followers']} followers | {'Not clothing-related' if not result['is_clothing'] else 'Insufficient posts or followers'}")

                    delay = random.uniform(10.0, 20.0)
                    print(f"   ⏳ Waiting {delay:.1f} seconds...")
                    time.sleep(delay)

                except InstagramBlockedError as e:
                    print(f"❌ Error: {str(e)} - Stopping script")
                    logging.error(f"Script stopped due to Instagram block: {str(e)}")
                    return

            # Save test results
            if test_results:
                logging.info("Saving test results to instagram_test_results.xlsx")
                df_test = pd.DataFrame(test_results)
                df_test = df_test[
                    ["num", "username", "page_name", "followers", "following", "posts", "bio", "last_post_date",
                     "is_clothing", "keywords"]]
                df_test.columns = ["num", "page_id", "page_name", "follower", "following", "posts", "bio",
                                   "last_post_date", "is_clothing", "which_keywords"]
                df_test.to_excel("output/instagram_test_results.xlsx", index=False)
                print(f"\n📊 Test results saved to instagram_test_results.xlsx")
                print(f"👗 Found {len([r for r in test_results if r['is_clothing']])}/5 clothing-related pages")

            # Add valid test results to main results
            results.extend(
                [r for r in test_results if r["is_clothing"] and r["posts_num"] >= 10 and r["followers_num"] >= 5000])

            # Save batch if 100 records reached
            if len([r for r in results if r["is_clothing"]]) >= 100 * batch_number:
                batch_results = [r for r in results if r["is_clothing"]][(batch_number - 1) * 100:batch_number * 100]
                save_batch_results(batch_results, batch_number)
                batch_number += 1

            # Prompt to continue
            if len(usernames) > 5:
                print(
                    f"\n⏸️ Paused after scraping 5 profiles. Continue with remaining {len(usernames) - 5} profiles? (Type 'yes' to continue, anything else to stop)")
                response = input().strip().lower()
                if response != "yes":
                    print("🛑 Stopping script as requested.")
                    logging.info("Script stopped by user after test scrape")
                    break

                # Continue with remaining profiles
                remaining_usernames = usernames[5:]
                for idx, username in enumerate(remaining_usernames, start=6):
                    if username in processed_usernames:
                        continue
                    print(f"\n{idx}/{len(remaining_usernames)}. Processing: {username}")
                    try:
                        result = scrape_instagram_profile(driver, username, first_attempt)
                        first_attempt = False
                        result["num"] = len([r for r in results if r["is_clothing"]]) + 1
                        processed_usernames.add(username)

                        if result["is_clothing"] and result["posts_num"] >= 10 and result["followers_num"] >= 5000:
                            results.append(result)
                            successful_scrapes += 1
                            clothing_pages += 1
                            print(
                                f"   ✅ Success: {result['page_name']} | {result['followers']} followers | Clothing-related | Keywords: {', '.join(result['keywords'])}")
                        else:
                            print(
                                f"   ❌ Skipped: {result['page_name']} | {result['followers']} followers | {'Not clothing-related' if not result['is_clothing'] else 'Insufficient posts or followers'}")

                        # Save batch if 100 records reached
                        if len([r for r in results if r["is_clothing"]]) >= 100 * batch_number:
                            batch_results = [r for r in results if r["is_clothing"]][
                                            (batch_number - 1) * 100:batch_number * 100]
                            save_batch_results(batch_results, batch_number)
                            batch_number += 1

                        delay = random.uniform(10.0, 20.0)
                        print(f"   ⏳ Waiting {delay:.1f} seconds...")
                        time.sleep(delay)

                    except InstagramBlockedError as e:
                        print(f"❌ Error: {str(e)} - Stopping script")
                        logging.error(f"Script stopped due to Instagram block: {str(e)}")
                        return

                    if len([r for r in results if r["is_clothing"]]) >= max_ids:
                        break

                # Update usernames
                usernames = [u for u in remaining_usernames if u not in processed_usernames]

            else:
                usernames = []

            # Save any remaining results
            remaining_results = [r for r in results if r["is_clothing"]][(batch_number - 1) * 100:]
            if remaining_results:
                save_batch_results(remaining_results, batch_number)

            if not usernames and len([r for r in results if r["is_clothing"]]) < max_ids:
                logging.info("No more usernames to process, searching Instagram for more IDs")
                new_ids = search_instagram_ids(driver, search_keywords,
                                               max_ids - len([r for r in results if r["is_clothing"]]))
                usernames.extend([uid for uid in new_ids if uid not in processed_usernames])
                logging.info(f"Collected {len(new_ids)} new usernames from Instagram search")

        # Save final results
        logging.info("Saving final results to instagram_results.xlsx")
        df_output = pd.DataFrame([r for r in results if r["is_clothing"]])
        if not df_output.empty:
            df_output = df_output[["num", "username", "page_name", "keywords"]]
            df_output.columns = ["number", "id", "page_name", "which_keywords"]
            df_output.to_excel("output/instagram_results.xlsx", index=False)

        print(f"\n✅ Finished! Successfully scraped {successful_scrapes}/{max_ids} profiles")
        print(f"👗 Found {clothing_pages}/{max_ids} clothing-related pages meeting criteria")
        print(f"📊 Final results saved to instagram_results.xlsx")
        print(f"📋 Log saved to selenium_log.txt")

    except Exception as e:
        logging.error(f"Main function error: {e}")
        print(f"❌ Error: {e}")

    finally:
        driver.quit()


if __name__ == "__main__":
    main()