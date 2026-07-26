# TP-Link Switch to Buttons

TP-Link light switches currently appear in home assistant as if they control a light switch. This makes sense for standard use, however I would like to repurpose them.

Most of the TS25 light switches that I have aren't actually connected to anything (they're not even connected to appliances/outlets, they're genuinely disconnected). This is intentional.

Instead, I would like to use these switches as generic Home Assistant buttons that I can use for arbitrary purposes. I don't even want them to be an on/off switch, I just want them to be buttons that can be pressed, etc.

Each TS25 switch has three buttons:
1. Brightness up
2. Brightness down
3. On/off switch

There are two states that the switch itself maintains:
1. The on/off-ness of the on/off switch
2. The brightness, of which there are 7 possible values (1-7)

I would like you to write a home assistant integration/addon/etc (whatever is appropriate) that can accomplish this.

# Testing/Deployment

For your testing, I would like you to use my live Home Assistant deployment (at https://hass.clamnet.io) to do this.

Please note: This is an ACTUAL, LIVE Home Assistant deployment. There are lots of other things here that you should not touch.

The light switch you should use for testing is "light.switch_d". You may do whatever you need with this switch.

You can access the Home Assistant deployment from this machine via `ssh hass`. If you need additional credentials to interact with the deployment, just let me know.

# Deliverable

Your deliverable for this project should be something that can be published/deployed and made available (presumably via HACS) to others.

If local deployment is fast for testing, that's fine. We'll just ultimately want to switch to something that has proper CI/CD set up later on.

This machine is set up to authenticate with my self-hosted GitLab instance at https://gitlab.samantha.wiki (auth'd with `glab` on the CLI). You can store your code in a (private for now) repository which you should create.

# Next Steps

Do some background research about how TS25's currently connect to Home Assistant, etc.

Then please ask additional clarifying questions for this task. If something I've said is wrong, please let me know.