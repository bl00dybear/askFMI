import time
import os
import subprocess

def run_crawler():
    print("Starting crawler job...")
    try:
        subprocess.run(["scrapy", "crawl", "secretary"], check=True)
        print("Crawler job finished successfully.")
    except subprocess.CalledProcessError as e:
        print(f"Crawler job failed with error: {e}")

if __name__ == "__main__":
    print("Crawler Scheduler Initialized. Running every 24 hours.")
    while True:
        run_crawler()
        # Sleep for 24 hours (86400 seconds)
        print("Sleeping for 24 hours...")
        time.sleep(86400)
