#!/usr/bin/env python3
"""Build the Letter Links Golf pages: text pages from DinnerPilot's privacy page, and the confirm,
account and join pages from SoccAR's. Run from the site folder, then run stamp.py:

    python3 .site/letterlinks_pages.py . && python3 .site/stamp.py

Re-running overwrites the pages in letterlinksgolf/.
"""
import html
import pathlib
import re
import sys

SITE = pathlib.Path(sys.argv[1])
tpl = (SITE / "dinnerpilot/privacy/index.html").read_text()

APP = "Letter Links Golf"
BASE = "letterlinksgolf"
SCHEME = "com.clubhouseapps.letterlinksgolf"
API = "https://rliexrtilnrilpkmcaws.supabase.co"
KEY = "sb_publishable_90wqJS3GyB4uDQGOp5LzkA_v1rB2OMJ"  # public key, the same one the app ships with
MAIL = '<a href="mailto:support@clubhouseapps.com">support@clubhouseapps.com</a>'
UPDATED = "January 2, 2027"
SIDE_ITEMS = [
    (f"/{BASE}/", f"About {APP}"),
    (f"/{BASE}/support/", "Support"),
    (f"/{BASE}/privacy/", "Privacy policy"),
    (f"/{BASE}/terms/", "Terms of service"),
    (f"/{BASE}/data-deletion/", "Delete your data"),
    (f"/{BASE}/account/", "Account help"),
]


def one(pattern, new, s):
    out, n = re.subn(pattern, lambda _: new, s, flags=re.S)
    assert n == 1, (pattern, n)
    return out


def page(rel, title, desc, h1, updated, prose):
    links = "".join(
        f'<li><a href="{h}"{" aria-current=" + chr(34) + "page" + chr(34) if h == "/" + rel else ""}>{t}</a></li>'
        for h, t in SIDE_ITEMS)
    s = one(r"<title>.*?</title>", f"<title>{title}</title>", tpl)
    s = one(r'<meta name="description" content="[^"]*">', f'<meta name="description" content="{html.escape(desc)}">', s)
    s = one(r'<link rel="canonical" href="[^"]*">', f'<link rel="canonical" href="https://clubhouseapps.com/{rel}">', s)
    s = one(r'<aside class="doc__side.*?</aside>', f'''<aside class="doc__side span-3" aria-label="{APP} help">
        <p class="t-label">{APP} help</p>
        <ul>{links}</ul>
        <a class="link" href="/#apps">More from Clubhouse Apps</a>
      </aside>''', s)
    upd = f'<p class="doc__updated">Last updated: {updated}</p>' if updated else ""
    s = one(r'<header class="doc__head">.*?</header>', f'''<header class="doc__head">
          <a class="t-label" href="/{BASE}/">{APP}</a>
          <h1>{h1}</h1>
          {upd}
        </header>''', s)
    s = one(r'<div class="prose">.*?</div>\n      </article>', f'<div class="prose">\n{prose}\n        </div>\n      </article>', s)
    body = s.split("<!-- /site:header -->")[1].split("<!-- site:footer-links -->")[0]
    assert "dinnerpilot" not in body.lower(), rel
    write(rel, s)


def write(rel, s):
    out = SITE / rel / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(s)
    print("wrote", rel)


landing = f'''  <p class="t-lead">Turn your daily word puzzle into a round of golf. Every puzzle is a par 4, every guess is a stroke, and your group plays for the day, the week and the season.</p>

  <h2>How it works</h2>
  <ul>
    <li><strong>One puzzle, one hole.</strong> Solve it in four guesses and you made par. Three is a birdie, two is an eagle.</li>
    <li><strong>Post in one tap.</strong> Share your result from the puzzle to Letter Links, or type it in.</li>
    <li><strong>Play with your group.</strong> Start a group, send the code to friends and family, and watch the leaderboard.</li>
    <li><strong>Talk a little trash.</strong> Group chat comes with reactions, golf stickers and small gifts.</li>
    <li><strong>See your game.</strong> Handicap, streaks and a scorecard for every round.</li>
  </ul>

  <h2>Your answers stay secret</h2>
  <p>{APP} keeps the number of guesses and the colored tile pattern, never the words you typed.</p>

  <h2>How to get it</h2>
  <p>{APP} is for iPhone and iPad and is being tested now. To ask about it, email {MAIL}.</p>

  <h2>Help</h2>
  <ul>
    <li><a href="/{BASE}/support/">Support</a>: how to reach us, and answers to common questions</li>
    <li><a href="/{BASE}/account/">Account help</a>: password resets and email links</li>
    <li><a href="/{BASE}/data-deletion/">Delete your data</a></li>
    <li><a href="/{BASE}/privacy/">Privacy policy</a> and <a href="/{BASE}/terms/">Terms of service</a></li>
  </ul>
  <p>{APP} is an independent scorekeeping game. It does not include a word puzzle, and it is not affiliated with or endorsed by the publisher of any word puzzle.</p>'''

support = f'''  <p class="t-lead">Questions, problems or ideas? We'd like to hear from you.</p>

  <div class="box">
    <h3>Contact us</h3>
    <p>Email: {MAIL}</p>
    <p>In the app: open the <strong>Me</strong> tab, tap the gear for <strong>Settings</strong>, then <strong>Contact support</strong>.</p>
    <p>If something isn't working, tell us what you were doing, your iPhone or iPad model, and the app version shown at the bottom of Settings. Never send us your password.</p>
  </div>

  <h2>Scores</h2>
  <h3>How do I post a score?</h3>
  <p>Finish your daily word puzzle, tap <strong>Share</strong> and pick <strong>Letter Links</strong>. You can also copy the result and tap <strong>Paste result</strong> on the Today tab, or pick your number of guesses by hand.</p>
  <h3>I don't see Letter Links when I tap Share</h3>
  <p>Swipe to the end of the row of apps, tap <strong>More</strong>, and add Letter Links to your favorites.</p>
  <h3>It says my result isn't recognized</h3>
  <p>Copy the whole result, including the puzzle number, the guess count and the colored squares. Sharing and pasting work for today's puzzle only.</p>
  <h3>I entered the wrong score</h3>
  <p>Tap <strong>Edit</strong> on the Today tab. You can change today's score until midnight.</p>
  <h3>How does scoring work?</h3>
  <p>Every puzzle is a par 4 and every guess is a stroke. The lowest total wins.</p>
  <ul>
    <li>1 guess: hole in one (3 under par)</li>
    <li>2 guesses: eagle (2 under)</li>
    <li>3 guesses: birdie (1 under)</li>
    <li>4 guesses: par (even)</li>
    <li>5 guesses: bogey (1 over)</li>
    <li>6 guesses: double bogey (2 over)</li>
    <li>Not solved, or a missed day: 3 over</li>
  </ul>

  <h2>Groups and friends</h2>
  <h3>How do I join a group?</h3>
  <p>Ask for the group's six-character code. Go to <strong>Groups</strong>, tap <strong>Join with a code</strong> and type it in. You will see the group before you join.</p>
  <h3>How do I invite people?</h3>
  <p>Open your group, tap <strong>Invite</strong>, and share the link or the code. Anyone with the code can join, so share it only with people you want to play with.</p>

  <h2>Signing in</h2>
  <h3>I can't get into my account</h3>
  <p>Sign in the same way you did the first time: Apple, Google or email. If you use email, tap <strong>Forgot password?</strong> for a reset link. If an email hasn't arrived, check your spam folder. There is more on our <a href="/{BASE}/account/">account help page</a>.</p>

  <h2>Reminders</h2>
  <h3>My daily reminder doesn't show up</h3>
  <p>In the app's Settings, check that <strong>Daily reminder</strong> is on. Then open your device's Settings and check that notifications are allowed for Letter Links.</p>

  <h2>Safety</h2>
  <h3>How do I report or block someone?</h3>
  <p>Touch and hold their message, or open their profile and tap the menu at the top right. Then pick <strong>Report</strong> or <strong>Block</strong>. They aren't told. If something is urgent, email us too.</p>

  <h2>Your data</h2>
  <h3>How do I delete my account?</h3>
  <p>Go to the <strong>Me</strong> tab, open <strong>Settings</strong> and tap <strong>Delete account</strong>. Our <a href="/{BASE}/data-deletion/">data deletion page</a> says what is removed and what stays. Our <a href="/{BASE}/privacy/">privacy policy</a> says what the app collects.</p>

  <p>{APP} keeps score. It does not include a word puzzle, and it is not affiliated with or endorsed by the publisher of any word puzzle.</p>'''

privacy = f'''  <p>Clubhouse Apps ("we," "our," or "us") operates the {APP} app for iPhone and iPad and the ClubhouseApps.com website. This Privacy Policy explains what {APP} collects, how we use it, who can see it, and your rights.</p>
  <p>By using {APP}, you agree to the practices described in this policy. If you do not agree, please do not use the app.</p>

  <h2>1. Information We Collect</h2>
  <p><strong>Account information:</strong> When you create an account, we collect your email address and your name, if you give it or choose to share it when signing in with Apple or Google. If you sign up with an email address and password, our authentication provider stores your password in hashed form; we never see it.</p>
  <p>When you sign in with Apple, or when we don't receive a name, your display name can start as the part of your email address before the @ sign. You can change it when you set up your profile, or later in Settings.</p>
  <p><strong>Profile:</strong> Your display name, username, avatar (an emoji or your initials and a color), time zone, and your choices about who can see your stats, handicap and streak.</p>
  <p><strong>Scores:</strong> The results you post: the puzzle date and number, how many guesses you used, and the colored tile pattern. We never receive the words you guessed.</p>
  <p><strong>Groups and play:</strong> The groups you create or join, rounds, matches, friends and friend requests, and any players you block.</p>
  <p><strong>Chat:</strong> Messages, reactions, stickers, gifts, score cards and photos you send, and when you sent them. Large photos are made smaller on your device before they are uploaded. We also store when you last opened each chat and whether you muted it.</p>
  <p><strong>Reports:</strong> If you report a player, message, score or group, we store the report, the reason and any details you add.</p>
  <p><strong>Technical information:</strong> When the app connects to our servers, our database provider records your IP address, the app version, basic device and software details, and the time. This keeps you signed in and helps us keep the service secure.</p>
  <p><strong>Sharing from another app:</strong> When you pick Letter Links from the share menu, it reads only the result you shared. If it can't be posted right away, the result waits on your device until the app can post it.</p>
  <p><strong>Clipboard:</strong> The app reads your clipboard only when you tap <strong>Paste result</strong>, <strong>Paste again</strong> or <strong>Paste code</strong>. It looks for a puzzle result or a group code and does not keep anything else you copied.</p>
  <p><strong>Information kept on your device:</strong> Your sign-in, settings and reminder times. Reminders are scheduled on your device.</p>
  <p><strong>What we don't collect:</strong> {APP} has no advertising and no third-party analytics or crash-reporting tools. We do not collect your location or read your contacts.</p>

  <h2>2. How We Use Your Information</h2>
  <ul>
    <li>To create and secure your account and sign you in</li>
    <li>To keep your scorecard and stats, and to run leaderboards, rounds and matches</li>
    <li>To deliver chat messages to the people in the chat</li>
    <li>To review reports and enforce our Terms</li>
    <li>To keep the service secure and fix problems</li>
    <li>To send service emails, such as confirming your email address and resetting your password</li>
    <li>To respond to you when you contact us for support</li>
  </ul>

  <h2>3. Third-Party Services</h2>
  <p>We share data with these companies to operate {APP}:</p>
  <ul>
    <li><strong>Supabase</strong>: cloud database, photo storage, authentication and server functions. Stores the information described above. Hosted in the United States.</li>
    <li><strong>Resend</strong>: sends account emails (email confirmation and password reset).</li>
    <li><strong>Apple and Google sign-in</strong>: optional ways to sign in, governed by Apple's and Google's privacy policies.</li>
    <li><strong>Cloudflare, GitHub Pages and Google Fonts</strong>: serve this website and its typefaces.</li>
  </ul>
  <p>We only use providers that protect your information to the same or an equal standard as this policy and Apple's App Store rules require.</p>
  <p>We do not sell your personal data, and we do not use it for advertising.</p>

  <h2>4. Who Can See Your Information</h2>
  <ul>
    <li><strong>Any signed-in player</strong> can see your display name, username and avatar.</li>
    <li><strong>Friends and people in your groups</strong> can see your scores. They can see your scorecard and stats too. You can choose in Settings to show your stats to all players, and to hide your handicap or streak.</li>
    <li><strong>People in a chat</strong> can see everything sent in that chat.</li>
    <li><strong>Public groups:</strong> if a group is set to public, any signed-in player can find it, see who is in it, and join without a code. Once they join, they can see the members' scores and the group chat. Groups are private unless an admin makes them public.</li>
    <li><strong>Reports:</strong> we can see every report. If you report something in a group's chat, that group's admins may see the report too.</li>
  </ul>
  <p>Your full email address is not shown to other players. Anyone with a private group's code can join it, so share the code only with people you want to play with.</p>

  <h2>5. Data Retention and Deletion</h2>
  <p>We keep your information for as long as your account is active. You can delete your account at any time in the app: go to the <strong>Me</strong> tab, open <strong>Settings</strong> and tap <strong>Delete account</strong>. Your profile, scores, memberships, and every message and photo you sent are removed right away, for everyone. For details, see our <a href="/{BASE}/data-deletion/">Data Deletion page</a>.</p>
  <p>When you unsend a message, its text is erased. When you unsend a photo, it disappears from the chat, but the stored file is not erased until you delete your account. To have it erased sooner, email {MAIL}. Our database provider keeps technical logs for a limited time.</p>
  <p><strong>Changing your mind:</strong> You can turn off reminders in Settings, turn off notifications in your device's settings, and change who sees your stats in Settings at any time. You can also disconnect {APP} in your Apple or Google account settings. If you signed in with Apple, the app asks Apple to disconnect it when you delete your account, and tells you how to do it yourself if that does not go through. It does not do this for Google.</p>

  <h2>6. Children's Privacy (COPPA)</h2>
  <p>{APP} is not intended for children under 13, and we do not knowingly collect information from them. If you believe a child under 13 has given us information, contact us and we will delete it.</p>

  <h2>7. Your Rights: GDPR (European Users)</h2>
  <p>If you are located in the European Economic Area, you have the right to access, correct, delete, and receive a portable copy of your personal data, and to object to certain processing. To exercise any of these rights, email us at {MAIL}. We will respond within 30 days.</p>

  <h2>8. Your Rights: CCPA (California Users)</h2>
  <p>If you are a California resident, you have the right to know what personal information we collect, the right to request deletion, and the right to opt out of the sale of your personal information. <strong>We do not sell your personal information.</strong> To exercise your rights, contact us at {MAIL}.</p>

  <h2>9. Cookies and Tracking (Website)</h2>
  <p>The {APP} pages on ClubhouseApps.com use no advertising cookies or third-party tracking scripts. Cloudflare may set cookies for security and performance. Most pages load their typefaces from Google Fonts, so Google receives your IP address when you open them. The email confirmation and account pages contact Supabase only when you tap a button on them.</p>

  <h2>10. Security</h2>
  <p>We use encrypted connections (TLS), database rules that limit what each player can reach, and token-based authentication. No method of transmission over the internet is 100% secure, but we take reasonable precautions to protect your data.</p>

  <h2>11. Changes to This Policy</h2>
  <p>We may update this Privacy Policy from time to time. When we do, we will update the "Last updated" date at the top of this page, and for material changes we will notify you within the app.</p>

  <h2>12. Contact Us</h2>
  <p><strong>Clubhouse Apps</strong><br />
  Email: {MAIL}<br />
  Website: <a href="https://clubhouseapps.com">clubhouseapps.com</a></p>'''

terms = f'''  <p>These Terms of Service ("Terms") govern your use of {APP}, provided by Clubhouse Apps ("we," "our," or "us"). By downloading or using {APP}, you agree to these Terms. If you do not agree, do not use the app.</p>

  <h2>1. Description of Service</h2>
  <p>{APP} turns the results of a daily word puzzle you play elsewhere into golf scores, with groups, leaderboards, matches and chat. It does not include the puzzle. {APP} is independent and is not affiliated with or endorsed by the publisher of any word puzzle.</p>

  <h2>2. Eligibility and Accounts</h2>
  <p>You must be at least 13 years old to use {APP}. If you are under 18, use it only with the permission of a parent or guardian. You are responsible for keeping your sign-in details private and for all activity under your account. Tell us at {MAIL} if you suspect unauthorized access.</p>

  <h2>3. Just for Fun</h2>
  <p>Scores, handicaps and standings are entered by players and are for entertainment. Gifts, stickers and titles in the app have no cash value. {APP} does not offer gambling, prizes or wagers, and you may not use it to run them.</p>

  <h2>4. Messages and Conduct</h2>
  <p>When you post a message, photo, name or group, you agree to:</p>
  <ul>
    <li>Be respectful. No harassment, threats, hate speech, sexual content, or content that is illegal or harmful. We have no tolerance for objectionable content or abusive users.</li>
    <li>Share only photos and content you have the right to share</li>
    <li>Not post spam, advertising, or other people's private information</li>
    <li>Not impersonate anyone</li>
  </ul>
  <p>You can report or block a player from their profile or a message. We review reports, may remove content that breaks these Terms, and may suspend or remove accounts.</p>

  <h2>5. Acceptable Use</h2>
  <p>You agree not to use {APP} for any unlawful purpose, attempt to reverse engineer the app, use automated tools to access the app or its servers, or try to access accounts, groups or chats that are not yours.</p>

  <h2>6. Intellectual Property</h2>
  <p>{APP}, its design, code and branding are the property of Clubhouse Apps. You are granted a limited, non-exclusive, non-transferable license to use the app. Content you create remains yours; you grant us a limited license to store, process and show it to other players as described in our <a href="/{BASE}/privacy/">Privacy Policy</a>, to provide the service.</p>

  <h2>7. Disclaimers</h2>
  <p>LETTER LINKS GOLF IS PROVIDED "AS IS" AND "AS AVAILABLE" WITHOUT WARRANTIES OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE, ACCURACY, AND NON-INFRINGEMENT. WE DO NOT WARRANT THAT THE SERVICE WILL BE UNINTERRUPTED, ERROR-FREE, OR FREE OF HARMFUL COMPONENTS. WE ARE NOT RESPONSIBLE FOR CONTENT POSTED BY USERS.</p>

  <h2>8. Limitation of Liability</h2>
  <p>TO THE MAXIMUM EXTENT PERMITTED BY APPLICABLE LAW, CLUBHOUSE APPS SHALL NOT BE LIABLE FOR ANY INDIRECT, INCIDENTAL, SPECIAL, CONSEQUENTIAL, OR PUNITIVE DAMAGES ARISING OUT OF OR IN CONNECTION WITH YOUR USE OF LETTER LINKS GOLF, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGES.</p>
  <p>Our total liability to you for any claims arising under these Terms shall not exceed the amount you paid us in the 12 months preceding the claim, or $10 USD, whichever is greater.</p>

  <h2>9. Indemnification</h2>
  <p>You agree to indemnify and hold harmless Clubhouse Apps from any claims, damages, losses, or expenses (including reasonable legal fees) arising from your use of {APP}, the content you post, or your violation of these Terms.</p>

  <h2>10. Third-Party Services</h2>
  <p>{APP} relies on services including Apple, Google, Supabase and Resend. Your use of those services is subject to their own terms and privacy policies.</p>

  <h2>11. Termination</h2>
  <p>You may stop using {APP} and delete your account at any time. We may suspend or terminate your access for violation of these Terms. Sections that by their nature survive termination (including disclaimers and limitations of liability) remain in effect.</p>

  <h2>12. Governing Law</h2>
  <p>These Terms are governed by the laws of the State of Maine, United States, without regard to its conflict of law principles. Any disputes shall be resolved in the courts of Maine, and you consent to personal jurisdiction there.</p>

  <h2>13. Changes to Terms</h2>
  <p>We may update these Terms from time to time and will notify you of material changes within the app or by email. Your continued use of {APP} after changes take effect means you accept the revised Terms.</p>

  <h2>14. Contact</h2>
  <p><strong>Clubhouse Apps</strong><br />
  Email: {MAIL}</p>'''

deletion = f'''  <p>You can delete your {APP} account, and the personal data that goes with it, at any time.</p>

  <div class="callout">
    <p><strong>Account deletion is permanent and cannot be undone.</strong> Your scores and stats cannot be recovered afterwards.</p>
  </div>

  <h2>What Gets Deleted</h2>
  <ul>
    <li>Your account, sign-in details and profile (email address, name, username and avatar)</li>
    <li>Every score you posted, and your stats</li>
    <li>Every message and photo you sent, in every chat and for everyone in it, including photos you unsent</li>
    <li>Your place in groups, rounds, matches and chats, and your friends list</li>
    <li>Your reactions, blocks, and the reports you made</li>
  </ul>

  <h2>What Stays</h2>
  <p>Groups you started stay with the people still in them. Messages other people sent stay too, including their replies to you. Reports that other people made about you stay, without a link to your account.</p>
  <p>If you signed in with Apple, the app asks Apple to disconnect {APP} when you delete your account. Apple asks you to confirm first. If that does not go through, or if you ask us by email, you can remove it yourself: on your iPhone, open the Settings app, tap your name, then <strong>Sign in with Apple</strong>, and delete Letter Links. If you signed in with Google, you can remove {APP} in your Google account's list of connected apps.</p>
  <p>Deletion from within the app happens immediately. Requests by email are processed within <strong>30 days</strong>.</p>

  <h2>How to Delete Your Account</h2>
  <div class="box">
    <h3>Option 1: Delete from within the app</h3>
    <ol class="steps">
      <li>Open Letter Links and sign in</li>
      <li>Go to the <strong>Me</strong> tab and open <strong>Settings</strong></li>
      <li>Tap <strong>Delete account</strong> and confirm</li>
    </ol>
  </div>

  <div class="box">
    <h3>Option 2: Ask us by email</h3>
    <p>Email {MAIL} with the subject line <strong>"Letter Links Account Deletion"</strong> from the address on your account. We will confirm when deletion is complete.</p>
  </div>

  <h2>Questions</h2>
  <p>If you have questions about deleting your data, contact {MAIL}. See also our <a href="/{BASE}/privacy/">Privacy Policy</a>.</p>'''

page(f"{BASE}/", f"{APP}: word puzzles into golf: Clubhouse Apps",
     "Turn your daily word puzzle into a round of golf and play against your friends and family.",
     "Turn word puzzles into golf", None, landing)
page(f"{BASE}/support/", f"{APP} support: Clubhouse Apps",
     f"How to contact {APP} support, and answers about scores, groups, sign-in and your data.",
     "Support", UPDATED, support)
page(f"{BASE}/privacy/", f"{APP} privacy policy: Clubhouse Apps",
     f"What {APP} collects, how it is used, and your rights over your data.", "Privacy policy", UPDATED, privacy)
page(f"{BASE}/terms/", f"{APP} terms of service: Clubhouse Apps",
     f"The terms for using {APP}.", "Terms of service", UPDATED, terms)
page(f"{BASE}/data-deletion/", f"Delete your {APP} data: Clubhouse Apps",
     f"How to delete your {APP} account and the data that goes with it, in the app or by email.",
     "Delete your data", UPDATED, deletion)


def standalone(name, extra):
    """confirm/, account/ and join/: SoccAR's page with this app's name, colors, links and project."""
    s = (SITE / "soccar" / name / "index.html").read_text()
    for a, b in extra + [
        ("https://iedearstycluccfmrjlk.supabase.co", API),
        ("sb_publishable_8y-94CHBZqHoyeEk62HmlA_YFDCzTH4", KEY),
        ('aria-label="SoccAR"', f'aria-label="{APP}"'),
        ("<span>Socc<b>AR</b></span>", "<span>Letter Links <b>Golf</b></span>"),
        ("soccar://", f"{SCHEME}://"),
        ("soccar-icon.png", "letterlinks-icon.png"),
        ("/soccar/", f"/{BASE}/"),
        ("--orange:#E86A00; --orange-deep:#C25700;", "--orange:#1F6B4A; --orange-deep:#17543A;"),
        ("#FFB066", "#E9C46A"),
        ("&copy; 2026", "&copy; 2027"),
    ]:
        if a in ("&copy; 2026",) or a in s:
            s = s.replace(a, b)
    s = s.replace("SoccAR", "Letter Links")
    assert "soccar" not in s.lower() and "iedear" not in s, name
    write(f"{BASE}/{name}", s)


standalone("confirm", [
    ('''      <p class="hint">SoccAR is in beta: if the button doesn't open it, open SoccAR from the TestFlight app.</p>\n''', ""),
    ("Otherwise sign in and tap <strong>Resend email</strong> for a new link.",
     "Otherwise create your account again with the same email to get a new link."),
])
standalone("account", [
    ("at least 6 characters", "at least 8 characters"),
    ('minlength="6"', 'minlength="8"'),
    ("a.length < 6", "a.length < 8"),
    ("If it asks you to confirm, tap <strong>Resend email</strong>.",
     "If it asks you to confirm, create your account again with the same email to get a new link."),
])
standalone("join", [
    ("You're invited to coach", "You're invited to play"),
    ("Another coach invited you to their team on SoccAR. Your invite code:", "A friend invited you to their group on Letter Links. Your join code:"),
    ("If the button doesn't open SoccAR, open it from your Home Screen (SoccAR is in beta on TestFlight).",
     "If the button doesn't open Letter Links, open it from your Home Screen (it is being tested on TestFlight)."),
    ("Sign in, then on the Home screen tap <strong>Coaches</strong> &rarr; <strong>Join a team</strong> and type the code.",
     "Sign in, go to <strong>Groups</strong>, tap <strong>Join with a code</strong> and type the code."),
    ("        <li>Codes work for 7 days.</li>\n", ""),
    ("Join a team on SoccAR", "Join a group on Letter Links"),
    ("Ask the team's coach for an invite code. Then open SoccAR, sign in, and on the Home screen tap <strong>Coaches</strong> &rarr; <strong>Join a team</strong>.",
     "Ask your friend for their group's join code. Then open Letter Links, sign in, go to <strong>Groups</strong> and tap <strong>Join with a code</strong>."),
])
