# import os
# import json
# import time
# import random
# from selenium import webdriver
# from selenium.webdriver.common.by import By
# from selenium.webdriver.chrome.options import Options
# from selenium.webdriver.chrome.service import Service
# from selenium.webdriver.support.ui import WebDriverWait
# from selenium.webdriver.support import expected_conditions as EC
# from selenium.common.exceptions import NoSuchElementException
# from webdriver_manager.chrome import ChromeDriverManager

# # ====== CONFIG ======
# USERNAME_TO_SCRAPE = "Srikanthc767"
# LOGIN_USERNAME = "ansari993142"
# LOGIN_PASSWORD = "ansari@123"
# OUTPUT_DIR = "output"
# SCREENSHOT_DIR = os.path.join(OUTPUT_DIR, "screenshots")
# COOKIE_FILE = "twitter_cookies.json"
# MAX_USERS = 30
# MAX_TWEETS = 5
# MAX_LIKES = 5

# os.makedirs(SCREENSHOT_DIR, exist_ok=True)

# # ====== DRIVER SETUP ======
# def get_stealth_driver():
#     options = Options()
#     options.add_argument("--window-size=1920,1080")
#     options.add_argument("--disable-blink-features=AutomationControlled")
#     options.add_experimental_option("excludeSwitches", ["enable-automation"])
#     options.add_experimental_option("useAutomationExtension", False)
#     options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/115 Safari/537.36")

#     driver = webdriver.Chrome(service=Service(ChromeDriverManager().install()), options=options)
#     driver.execute_cdp_cmd("Page.addScriptToEvaluateOnNewDocument", {
#         "source": "Object.defineProperty(navigator, 'webdriver', {get: () => undefined})"
#     })
#     return driver

# driver = get_stealth_driver()

# # ====== UTILITIES ======
# def human_type(element, text):
#     for char in text:
#         element.send_keys(char)
#         time.sleep(random.uniform(0.1, 0.25))

# def save_cookies():
#     with open(COOKIE_FILE, "w") as f:
#         json.dump(driver.get_cookies(), f)

# def load_cookies():
#     with open(COOKIE_FILE, "r") as f:
#         cookies = json.load(f)
#     for cookie in cookies:
#         driver.add_cookie(cookie)

# # ====== LOGIN ======
# def login():
#     driver.get("https://twitter.com/login")
#     time.sleep(5)
#     username_input = driver.find_element(By.NAME, "text")
#     human_type(username_input, LOGIN_USERNAME)
#     driver.find_element(By.XPATH, '//span[text()="Next"]').click()
#     time.sleep(3)

#     try:
#         human_type(driver.find_element(By.NAME, "text"), LOGIN_USERNAME)
#         driver.find_element(By.XPATH, '//span[text()="Next"]').click()
#         time.sleep(2)
#     except:
#         pass

#     password_input = driver.find_element(By.NAME, "password")
#     human_type(password_input, LOGIN_PASSWORD)
#     driver.find_element(By.XPATH, '//span[text()="Log in"]').click()
#     time.sleep(5)
#     save_cookies()
#     print("✅ Logged in and cookies saved.")

# def login_with_cookies():
#     driver.get("https://twitter.com/")
#     time.sleep(3)
#     if os.path.exists(COOKIE_FILE):
#         load_cookies()
#         driver.refresh()
#         time.sleep(5)
#         print("✅ Logged in using cookies.")
#     else:
#         login()

# # ====== SCRAPING ======
# def get_bio(username):
#     print(f"📄 Getting bio of {username}")
#     driver.get(f"https://twitter.com/{username}")
#     time.sleep(4)
#     try:
#         bio_element = driver.find_element(By.XPATH, '//div[@data-testid="UserDescription"]')
#         return bio_element.text.strip()
#     except:
#         return ""

# def get_tweets(username, count=MAX_TWEETS):
#     print(f"📝 Getting last {count} tweets")
#     driver.get(f"https://twitter.com/{username}")
#     time.sleep(4)
#     tweets_data = []
#     tweet_elements = driver.find_elements(By.XPATH, '//article[@data-testid="tweet"]')

#     for i, tweet in enumerate(tweet_elements[:count]):
#         try:
#             driver.execute_script("arguments[0].scrollIntoView(true);", tweet)
#             time.sleep(1)
#             text = tweet.text.strip()
#             path = os.path.join(SCREENSHOT_DIR, f"tweet_{i}.png")
#             tweet.screenshot(path)
#             tweets_data.append({
#                 "tweet_content": text,
#                 "tweet_screenshot": path
#             })
#         except:
#             continue
#     return tweets_data

# def get_likes(username, count=MAX_LIKES):
#     print(f"❤️ Getting last {count} liked tweets")
#     driver.get(f"https://twitter.com/{username}/likes")
#     time.sleep(4)
#     likes_data = []
#     liked_elements = driver.find_elements(By.XPATH, '//article[@data-testid="tweet"]')
#     for i, tweet in enumerate(liked_elements[:count]):
#         try:
#             driver.execute_script("arguments[0].scrollIntoView(true);", tweet)
#             time.sleep(1)
#             text = tweet.text.strip()
#             path = os.path.join(SCREENSHOT_DIR, f"like_{i}.png")
#             tweet.screenshot(path)

#             username_elem = tweet.find_element(By.XPATH, './/div[@data-testid="User-Names"]//a[contains(@href, "/") and not(contains(@href, "/status"))]')
#             user_url = username_elem.get_attribute("href")
#             liked_username = user_url.split("/")[-1].strip()
#             liked_bio = get_bio(liked_username)

#             likes_data.append({
#                 "liked_tweet_content": text,
#                 "liked_tweet_username": liked_username,
#                 "liked_tweet_profile_bio": liked_bio,
#                 "liked_tweet_screenshot": path
#             })
#         except Exception as e:
#             print(f"❌ Error processing like {i}: {e}")
#             continue
#     return likes_data

# # ====== FOLLOWERS/FOLLOWING ======
# def extract_user_cards(label="following"):
#     cards = driver.find_elements(By.XPATH, '//div[@data-testid="UserCell"]')
#     users = []
#     seen = set()

#     for card in cards:
#         try:
#             avatar = card.find_element(By.XPATH, './/div[starts-with(@data-testid, "UserAvatar-Container-")]')
#             data_testid = avatar.get_attribute("data-testid")
#             username = data_testid.replace("UserAvatar-Container-", "").strip()

#             name_elem = card.find_element(By.XPATH, './/div[@dir="auto"]/span')
#             name = name_elem.text.strip()

#             try:
#                 bio_elem = card.find_element(By.XPATH, './/div[@data-testid="UserDescription"]')
#                 bio = bio_elem.text.strip()
#             except NoSuchElementException:
#                 bio = ""

#             if username not in seen:
#                 users.append({
#                     f"{label}_username": username,
#                     f"{label}_name": name,
#                     f"{label}_bio": bio,
#                     f"{label}_url": f"https://twitter.com/{username}"
#                 })
#                 seen.add(username)
#         except:
#             continue

#     return users

# def scrape_user_list(url, label):
#     print(f"\n🔍 Scraping {label} from {url}")
#     driver.get(url)

#     try:
#         WebDriverWait(driver, 15).until(
#             EC.presence_of_element_located((By.XPATH, '//div[@data-testid="UserCell"]'))
#         )
#     except:
#         print(f"⚠️ No {label} users loaded.")
#         return []

#     users = []
#     last_height = driver.execute_script("return document.body.scrollHeight")
#     scroll_attempts = 0

#     while len(users) < MAX_USERS and scroll_attempts < 10:
#         new_users = extract_user_cards(label)
#         initial_count = len(users)

#         seen_usernames = {u[f"{label}_username"] for u in users}
#         for user in new_users:
#             if user[f"{label}_username"] not in seen_usernames:
#                 users.append(user)

#         driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
#         time.sleep(random.uniform(2.5, 4))

#         new_height = driver.execute_script("return document.body.scrollHeight")
#         if new_height == last_height:
#             scroll_attempts += 1
#         else:
#             scroll_attempts = 0
#             last_height = new_height

#         print(f"➡️ Found {len(users)} total {label} users so far...")

#     return users[:MAX_USERS]

# # ====== RUN SCRIPT ======
# login_with_cookies()

# output = {
#     "user_profile": {
#         "username": USERNAME_TO_SCRAPE,
#         "bio": get_bio(USERNAME_TO_SCRAPE)
#     },
#     "tweets": get_tweets(USERNAME_TO_SCRAPE),
#     "likes": get_likes(USERNAME_TO_SCRAPE),
#     "following": scrape_user_list(f"https://twitter.com/{USERNAME_TO_SCRAPE}/following", "following"),
#     "followers": scrape_user_list(f"https://twitter.com/{USERNAME_TO_SCRAPE}/followers", "follower")
# }

# os.makedirs(OUTPUT_DIR, exist_ok=True)
# json_path = os.path.join(OUTPUT_DIR, f"{USERNAME_TO_SCRAPE}_twitter_data.json")
# with open(json_path, "w", encoding="utf-8") as f:
#     json.dump(output, f, ensure_ascii=False, indent=2)

# print(f"\n✅ Done! Data saved to: {json_path}")
# driver.quit()








import re

# List of classes you want to extract
target_classes = [
    "socpop", "mad-theme", "header_wrapper", "header_container",
    "menu_icon_container", "menu_icon", "logo_container", "button_container",
    "watchlive_btn", "lognin_btn", "wallet_overlay_wrapper"
]

# Read CSS file
with open("main.0b79bb7d5e7607511c88.1680321857644.css", "r") as f:
    css_content = f.read()

# Pattern to match CSS selectors
pattern = re.compile(r'(?s)([^{}]+){([^}]+)}')

# Store results
matched_rules = []

for selector, rules in pattern.findall(css_content):
    for cls in target_classes:
        if f'.{cls}' in selector:
            matched_rules.append(f"{selector} {{{rules}}}")
            break

# Save to file
with open("filtered_styles.css", "w") as f:
    f.write("\n\n".join(matched_rules))












