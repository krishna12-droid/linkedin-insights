# How to Get Your LinkedIn Cookie (li_at)

The reason the AI in your console script couldn't find it is because the cookie is **secure** (HttpOnly), meaning standard scripts cannot see it. You must effective manually view it in the Developer Tools storage.

## Steps
1. **Open Developer Tools**
   - Press `F12` or `Ctrl+Shift+I` on your LinkedIn tab.

2. **Go to "Application" Tab**
   - In the top bar of the DevTools window, look for looking for tabs like `Elements`, `Console`, `Sources`.
   - You might need to click the `>>` (double arrow) icon if `Application` is hidden.
   - Click **Application**.

3. **Find Cookies**
   - In the left sidebar, scroll down to the **Storage** section.
   - Expand the **Cookies** folder.
   - Click on `https://www.linkedin.com`.

4. **Copy the Value**
   - In the main list, look for the Name `li_at`.
   - Click on that row.
   - Copy the long string in the **Value** column (it looks like `AQPDAA...`).

## Where to Put It
Create a file named `.env` in your project folder (`c:\Users\rk100\.gemini\antigravity\scratch\linkedin_insights\.env`) and paste it like this:

```env
# Authenticated LinkedIn Scraping
LI_AT_COOKIE="AQEDARC.........(your_full_cookie_value)........."
```

Then restart your app:
```bash
docker compose up -d
```
