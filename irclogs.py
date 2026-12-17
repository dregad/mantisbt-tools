#!/usr/bin/env -S python3 -u

# Processes the Supybot ChannelLogger's log directory and generates
# html pages for the IRC logs
# Assumes that the dir / log file names do not have a leading '#'

import datetime
import re
import os
import subprocess
import sys
import glob
from os import path
from pathlib import Path


# ---------------------------------------------------------------------

# Directory where ChannelLogger stores the raw IRC logs
source_dir = '/tmp/ChannelLogger'

# Web server directory from which the html pages are served
target_dir = '/tmp/irclogs'

# Regex for IRC logs archives to process
regexstr_channel = '(?:mantishelp)'

# ---------------------------------------------------------------------


def log(msg):
    """
    Prints log message with timestamp
    """
    print("{}  {}".format(
        datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        msg
    ))


def check_path(p):
    """
    Converts path to absolute and check that it exists
    """
    p = path.abspath(p)
    if not path.isdir(p):
        print("ERROR: %s is not a directory" % p)
        exit(1)
    return p


def run_logs2html(channel, dir_name):
    """
    Runs the Log2html script for specified directory if the most
    recent log file does not have a corresponding and up-to-date
    html file
    """

    # Get most recent log file
    path_recent_log = max(glob.glob(path.join(dir_name, '*.log')))
    path_recent_html = path_recent_log + '.html'

    # Check that html file corresponding to most recent log
    # exists and is actually more recent than the log file
    if (
            path.exists(path_recent_html) and
            path.getmtime(path_recent_log) <= path.getmtime(path_recent_html)):
        print("up-to-date html exists for newest log file %s" % (
            path.basename(path_recent_log)
        ))
    else:
        msg = "IRC logs of #%s" % channel
        cmd = "logs2html --title='%s' --prefix='%s for ' %s" % (
            msg, msg, dir_name
        )
        print("generating html - %s" % cmd)
        # Execute logs2html, redirect stderr to stdout for logging purposes
        subprocess.check_call(cmd, shell=True, stderr=sys.stdout.fileno())


def convert_logs(source):
    """
    Process source path, convert all logs to html
    """

    # Building a list of channels to generate index page later
    channels = dict()

    regex_channel = re.compile(regexstr_channel)

    # The directories in source are our logged channels
    dirs = [d for d in Path(source).iterdir() if d.is_dir()]
    for channel in sorted(dirs):
        path_src_channel = path.join(source, channel)
        channels[channel.name] = set()

        # Skip if channel not matching spec
        if not regex_channel.match(channel.name):
            print(f"Skipping #{channel.name}")
            continue

        print("Processing channel #%s " % channel.name)

        # Check for presence of subdirectories (= years)
        subdirs = [d for d in channel.iterdir() if d.is_dir()]
        if subdirs:
            # Found some (directories.timestamp is True), process them
            for year in sorted(subdirs):
                channels[channel.name].add(year.name)
                print("\t%s:" % year.name, end=' ')
                run_logs2html(channel.name, year)
        else:
            # Empty dirlist = no dir rotation setup, all files are here
            print("\t", end=' ')
            run_logs2html(channel, channel)

    print("html files generation completed")
    print()

    return channels


def www_update(source, target):
    """
    Copies the generated html pages to the web server
    """
    log("Copying HTML pages to '%s'" % target)
    rsync = "rsync -av --delete --exclude=*.log %s/ %s" % (
        source, target
    )
    print(rsync)
    print()
    exitcode = subprocess.call(rsync, shell=True)
    if exitcode != 0:
        log('ERROR: rsync call failed with exit code %i' % exitcode)


# ---------------------------------------------------------------------

log('Converting logfiles')

source_dir = check_path(source_dir)
target_dir = check_path(target_dir)

convert_logs(source_dir)
www_update(source_dir, target_dir)

log('Completed\n%s' % ('-' * 80))
