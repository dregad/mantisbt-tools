#!/usr/bin/env python3

# Processes the Supybot ChannelLogger's log directory and generates
# html pages for the IRC logs
# Assumes that the dir / log file names do not have a leading '#'

import glob
import logging
import os
from os import path
import re
import subprocess
import sys

# ---------------------------------------------------------------------

# Configure logging to flush immediately to stdout with timestamps
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    stream=sys.stdout,
)

# Directory where ChannelLogger stores the raw IRC logs
source_dir = '/home/supybot/mantisbot/logs/ChannelLogger'

# Web server directory from which the html pages are served
target_dir = '/srv/www/irclogs'

# Regex for IRC logs archives to process
regexstr_channel = '(?:mantis)'

# ---------------------------------------------------------------------


def check_path(p):
    """
    Converts path to absolute and check that it exists
    """
    p = path.abspath(p)
    if not path.isdir(p):
        logging.error("%s is not a directory", p)
        sys.exit(1)
    return p


def run_logs2html(channel, dir_name, prefix=""):
    """
    Runs the Log2html script for specified directory if the most
    recent log file does not have a corresponding and up-to-date
    html file
    """
    log_files = glob.glob(path.join(dir_name, "*.log"))
    if not log_files:
        logging.warning("%sNo log files found in %s", prefix, dir_name)
        return

    # Get most recent log file
    path_recent_log = max(log_files)
    path_recent_html = path_recent_log + ".html"

    # Check that html file corresponding to most recent log
    # exists and is actually more recent than the log file
    if path.exists(path_recent_html) and path.getmtime(
        path_recent_log
    ) <= path.getmtime(path_recent_html):
        logging.info(
            "%sup-to-date html exists for newest log file %s",
            prefix,
            path.basename(path_recent_log),
        )
    else:
        msg = f"IRC logs of #{channel}"
        cmd = f"logs2html --title='{msg}' --prefix='{msg} for ' {dir_name}"
        logging.info("%sgenerating html - %s", prefix, cmd)
        # Execute logs2html, redirect stderr to stdout for logging purposes
        subprocess.run(cmd, shell=True, stderr=subprocess.STDOUT, check=True)


def convert_logs(source):
    """
    Process source path, convert all logs to html
    """
    # Building a list of channels to generate index page later
    channels = dict()
    regex_channel = re.compile(regexstr_channel)

    # The directories in source are our logged channels
    for channel in next(os.walk(source))[1]:
        path_src_channel = path.join(source, channel)
        channels[channel] = set()

        # Skip if channel not matching spec
        if not regex_channel.match(channel):
            continue

        logging.info("Processing channel #%s", channel)

        # Check for presence of subdirectories
        dirlist = frozenset(next(os.walk(path_src_channel))[1])
        if dirlist:
            # Found some (directories.timestamp is True), process them
            for subdir in sorted(dirlist):
                channels[channel].add(subdir)
                run_logs2html(
                    channel,
                    path.join(path_src_channel, subdir),
                    prefix=f"\t{subdir}: ",
                )
        else:
            # Empty dirlist = no dir rotation setup, all files are here
            run_logs2html(channel, path_src_channel, prefix="\t")

    logging.info("html files generation completed")
    return channels


def www_update(source, target):
    """
    Copies the generated html pages to the web server
    """
    logging.info("Copying HTML pages to '%s'", target)
    rsync = f"rsync -av --delete --exclude=*.log {source}/ {target}"
    logging.info(rsync)

    exitcode = subprocess.call(rsync, shell=True)
    if exitcode != 0:
        logging.error("rsync call failed with exit code %i", exitcode)


# ---------------------------------------------------------------------

logging.info("Converting logfiles")

source_dir = check_path(source_dir)
target_dir = check_path(target_dir)

convert_logs(source_dir)
www_update(source_dir, target_dir)

logging.info("Completed\n%s", "-" * 80)
