import asyncio
import random
import math
import os
import argparse
from playwright.async_api import async_playwright

# Configuration
Target_URL = "https://thenanobutton.com/"
MAX_CLICKS_PER_SESSION = 10000
# New fresh profile directory
USER_DATA_DIR = os.path.join(os.getcwd(), "bot_profile")

async def human_move(page, target):
    """Moves mouse to target using a human-like path."""
    try:
        box = await target.bounding_box()
        if not box:
             return

        target_x = box['x'] + box['width'] / 2 + random.uniform(-10, 10)
        target_y = box['y'] + box['height'] / 2 + random.uniform(-10, 10)
        
        await page.mouse.move(target_x, target_y, steps=random.randint(25, 50))
        await asyncio.sleep(random.uniform(0.1, 0.3))
    except Exception:
        pass

async def get_counter_value(page):
    try:
        element = await page.get_by_text("Nyano", exact=False).first
        if element:
            text = await element.inner_text()
            return int(text.replace("Nyano", "").replace(",", "").strip())
    except Exception:
        return 0
    return 0

async def is_verification_failed(page):
    """Checks for failure messages or active challenges."""
    failure_keywords = ["Verification failed", "Troubleshoot", "challenge-error"]
    try:
        content = await page.content()
        for kw in failure_keywords:
            if kw in content:
                return True
        for frame in page.frames:
            try:
                frame_content = await frame.content()
                for kw in failure_keywords:
                    if kw in frame_content:
                        return True
            except:
                pass
    except:
        pass
    return False

async def is_captcha_unsolved(page):
    """Checks if there is a visible checkbox in any turnstile frame."""
    for frame in page.frames:
        if "turnstile" in frame.url or "challenges" in frame.url:
            try:
                 checkbox = await frame.query_selector("input[type='checkbox']")
                 if checkbox:
                     return True
            except:
                pass
    return False

async def solve_captcha(page):
    """Hunts for Turnstile and tries to click."""
    print(">> Scanning for Captcha to click...")
    
    # Click neutral area first
    print("Clicking neutral area to focus page...")
    try:
        await page.mouse.click(random.randint(10, 100), random.randint(10, 100))
    except:
        pass
    await asyncio.sleep(0.5)

    frames = page.frames
    print(f"DEBUG: Scanning {len(frames)} frames for captcha...")
    
    target_frame = None
    target_checkbox = None

    # Strategy 1: Find by URL and attempt click
    for frame in frames:
        if "turnstile" in frame.url or "challenges" in frame.url:
            print(f"Match by URL: {frame.url[:40]}")
            target_frame = frame
            
            # Attempt 1: Checkbox Locator (waits for it)
            try:
                print("Attempting to click input[type='checkbox']...")
                await frame.locator("input[type='checkbox']").click(timeout=3000, delay=random.randint(50, 150))
                return True
            except Exception as e:
                print(f"Checkbox locator failed: {e}")
            
            # Attempt 2: Click text "Verify you are human"
            try:
                print("Attempting to click text 'Verify you are human'...")
                await frame.get_by_text("Verify you are human", exact=False).click(timeout=2000, delay=random.randint(50, 150))
                return True
            except Exception as e:
                 print(f"Text locator failed: {e}")
            
            break # Found the frame, if we failed clicks, we fall through to fallback

    # Strategy 2: If we didn't find the frame by URL OR (importantly) if we found it but failed to click
    # we might want to try scanning ALL frames for the checkbox locator.
    
    if not target_frame:
        print("No URL match. Scanning all frames for checkbox locator...")
        for frame in frames:
            try:
                # fast check
                if await frame.locator("input[type='checkbox']").count() > 0:
                     print(f"Found checkbox in generic frame: {frame.url[:40]}")
                     target_frame = frame
                     await frame.locator("input[type='checkbox']").click(timeout=2000)
                     return True
            except:
                continue

    if target_frame:
        # Fallback: Center of frame (used if specific selectors failed)
        print("Attempting generic click on Captcha Frame...")
        try:
             frame_elem = await target_frame.frame_element()
             box = await frame_elem.bounding_box()
             if box:
                 x = box['x'] + box['width']/2
                 y = box['y'] + box['height']/2
                 print(f"Clicking center: {x}, {y}")
                 await page.mouse.move(x, y, steps=10)
                 await page.mouse.click(x, y, delay=200)
                 return True
        except Exception as e2:
             print(f"Center click failed: {e2}")
        
        # Last resort: body click
        try:
            await target_frame.click("body", delay=200)
            return True
        except:
            pass
    
    print("No automated solution found. DIAGNOSTICS:")    
    try:
        await page.screenshot(path="debug_captcha_fail.png")
        print("Saved debug_captcha_fail.png")
        
        print("--- FRAMES INFO ---")
        for f in frames:
             print(f"Url: {f.url}")
             try:
                 # Dumping a snippet of body content for keyword search
                 c = await f.content()
                 print(f"Body len: {len(c)}")
                 if "Turnstile" in c or "Verify" in c or "checkbox" in c:
                      print(f"   Potential match in content! Snippet: {c[:200]}...")
             except:
                 pass
        print("-------------------")
    except Exception as e:
        print(f"Diagnostics failed: {e}")

    return False

async def run(wallet_address):
    async with async_playwright() as p:
        # Check for system Chrome
        executable_path = None
        possible_paths = [
            "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            "/usr/bin/google-chrome",
        ]
        for path in possible_paths:
            if os.path.exists(path):
                executable_path = path
                print(f"Using System Chrome: {path}")
                break
        
        args = [
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-infobars",
                "--start-maximized"
        ]
        
        if not os.path.exists(USER_DATA_DIR):
            os.makedirs(USER_DATA_DIR)
            
        print(f"Launching persistent browser profile at: {USER_DATA_DIR}")
        
        context_args = {
            "user_data_dir": USER_DATA_DIR,
            "headless": False,
            "args": args,
            "viewport": {'width': 1280, 'height': 800},
            "device_scale_factor": 2,
        }
        
        if executable_path:
             context_args["executable_path"] = executable_path
        else:
             context_args["user_agent"] = "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/121.0.0.0 Safari/537.36"

        context = await p.chromium.launch_persistent_context(**context_args)
        page = context.pages[0] if context.pages else await context.new_page()

        print(f"Navigating to {Target_URL}...")
        await page.goto(Target_URL)
        await page.wait_for_timeout(5000)

        while True:
            # 1. Check for Block
            failed = await is_verification_failed(page)
            unsolved = await is_captcha_unsolved(page)
            
            if failed or unsolved:
                print("\n!!! BLOCK DETECTED !!!")
                await page.mouse.up() # Ensure mouse is up
                
                print("Attempting to auto-solve...")
                solved_action = await solve_captcha(page)
                
                if solved_action:
                    print("Interaction attempted. Waiting 5s...")
                    await asyncio.sleep(5)
                else:
                    print("Could not find interactive captcha element. Waiting 2s...")
                    await asyncio.sleep(2)
                
                if await is_verification_failed(page) or await is_captcha_unsolved(page):
                     print(">>> PAUSING FOR USER INTERVENTION. Please solve manually. <<<")
                     while await is_verification_failed(page) or await is_captcha_unsolved(page):
                         await asyncio.sleep(1)
                     print("Issue resolved. Resuming...")
                else:
                     print("Auto-solve appears SUCCESSFUL! Resuming...")
                
                continue 

            # 2. Pulse Hold Strategy (3 seconds)
            button = await page.query_selector("div.noselect")
            if button:
                # print("Pressing button (Pulse)...")
                await human_move(page, button)
                await page.mouse.down()
                
                # Hold for ~3 seconds
                hold_time = random.uniform(2.8, 3.2)
                start_hold = asyncio.get_event_loop().time()
                
                interrupted = False
                while asyncio.get_event_loop().time() - start_hold < hold_time:
                    await asyncio.sleep(0.1)
                    if await is_verification_failed(page) or await is_captcha_unsolved(page):
                        print("Interrupted by Verification during hold! Releasing.")
                        await page.mouse.up()
                        interrupted = True
                        break
                
                if not interrupted:
                    await page.mouse.up()
                    # print("Pulse complete. Waiting...")
                    # Reduced sleep as requested
                    await asyncio.sleep(random.uniform(0.1, 0.3))
            else:
                print("Button not found? Waiting...")
                await asyncio.sleep(2)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Nano Clicker Bot")
    parser.add_argument("--wallet", type=str, required=True, help="Your Nano wallet address")
    args = parser.parse_args()
    
    asyncio.run(run(args.wallet))
