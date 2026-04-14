from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import time
import datetime
import os
import logging
import pandas as pd

# The imports below were added by zakisalahuddin
from selenium.webdriver.chrome.service import Service 
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.action_chains import ActionChains
from bs4 import BeautifulSoup
from dotenv import load_dotenv

# zakisalahuddin: If we plan on running this as a scheduled task (unknown if it works yet), we may need to adjust the current working directory to the project directory
os.chdir(os.path.dirname(__file__))

# zakisalahuddin: We will choose how many jobs to scrape by modifying the .env file in the project directory.
# The following two lines retrieve the number of jobs we want to scrape
load_dotenv()
JOBS_TO_SCRAPE = int(os.environ["JOBS_TO_SCRAPE"])

# zakisalahuddin: Moving these lines of code up here, in order to write to the Excel file, adding entries in one-by-one
# Get current date and time for directory name
now = datetime.datetime.now()
directory_name = f"JobData"
file_path = os.path.join(directory_name, f"JobData_{now.strftime('%Y-%m-%d_%H-%M')}.xlsx")

# Create directory if it does not exist
os.makedirs(directory_name, exist_ok=True)

# Create a folder for logging
log_folder = 'logs'
if not os.path.exists(log_folder):
    os.makedirs(log_folder)

# Create a subfolder with the current date
current_date = datetime.datetime.now().strftime('%Y-%m-%d')
subfolder = os.path.join(log_folder, current_date)
if not os.path.exists(subfolder):
    os.makedirs(subfolder)
    
log_file = os.path.join(subfolder, 'JobData.log')
logging.basicConfig(filename=log_file, level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

current_time = datetime.datetime.now().strftime('%Y-%m-%d_%H-%M')
logging.info(f"Script Started Running at: {current_time}")

# Initialize WebDriver

# Following lines were removed as Selenium now handles WebDriver installation as of November 1, 2022.
# service = Service("chromedriver.exe") # zakisalahuddin added this, just providing the path to the chromedriver.exe (which was added)
# options = Options() # zakisalahuddin: We need custom options to suppress irrelevant messages regarding selenium
# options.add_argument("--log-level=3") # zakisalahuddin: Suppress messages like "Created TensorFlow Lite XNNPACK delegate for CPU." in the output
# driver = webdriver.Chrome(service=service, options=options)  # Replace this with the appropriate web driver you're using (Chrome, Firefox, etc.)

driver = webdriver.Chrome()

# Open the URL of the webpage
url = "https://hiring.cafe/"
driver.get(url)

# Automatically scroll the page
scroll_pause_time = 2  # Pause between each scroll
screen_height = driver.execute_script("return window.screen.height;")  # Browser window height

i = 1
j = 1
# zakisalahuddin: Let's keep a count of how many job postings we've scraped
jobs_scraped = 0
sufficient_jobs_scraped = False
all_jobs_scraped = False

# Set to keep track of already processed elements
processed_divs = set()

# List to store all the job data
job_data = []

while jobs_scraped < JOBS_TO_SCRAPE or sufficient_jobs_scraped is False:
    if j >= 2:
        break

    time.sleep(2)
    # Scroll down
    driver.execute_script(f"window.scrollTo(0, {screen_height * i});")
    i += 1
    time.sleep(scroll_pause_time)
    
    # Fetch the data using Selenium after all data is loaded
    # zakisalahuddin: Sometimes the "div" count is 0, which terminates the script instantly. Probably just an issue for me.
    divs = []
    while len(divs) == 0:
        divs = driver.find_elements(By.CSS_SELECTOR, ".my-masonry-grid_column>div")
    # print(len(divs))
    
    for div in divs:
        # Check if this div has already been processed
        if div in processed_divs:
            continue  # Skip if already processed
        
        # Reset the counter
        j = 0
        processed_divs.add(div)  # Add to the set of processed elements
        
        # Initialize variables with default value "N/A"
        # zakisalahuddin added "applicationLink"
        applicationLink, title, locations, jobTypes, companyName, aboutCompany, requirements, compensation, tech = "N/A", "N/A", "N/A", "N/A", "N/A", "N/A", "N/A", "N/A", "N/A"
        
        # zakisalahuddin: I'm not sure if EC works with ActionChains, but this seems to work. 
        # zakisalahuddin: "while True" is needed so the script constantly tries to hover to the job posting until successful.
        while True:
            try:
                # Application link
                hover_to_application = ActionChains(driver).move_to_element(div).perform()  # Added by zakisalahuddin: Simulate hovering over the application, so "Apply Directly" is visible
                soup = BeautifulSoup(driver.page_source, "html.parser")  # zakisalahuddin: BeautifulSoup is a cool library that parses HTML (and other types of text, like XML - I think), I find it more convenient to use than Selenium out-of-the-box.
                applicationLink = soup.find("a", {"class": "py-2"})["href"]  # Find an a(nchor)-element with a "py-2" class and get the href URL. Only 4 results came up when searching "py-2", one of which was the only a(nchor) element containing the application link
                # print(applicationLink)
                break
            except:
                pass

        # input("Press [ENTER] to continue")

        try:
            # Title
            title = WebDriverWait(div, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "flex.flex-col.w-fit.mr-12"))
            ).find_element(By.CLASS_NAME, "font-bold.text-start.mt-1.line-clamp-2").text
        # IGNORE THESE COMMENTS I MADE FOR NOW
        # zakisalahuddin: I haven't tested this, but theoretically, this should handle putting an abnormally large number of jobs to scrape in .env
        # zakisalahuddin: Also, every job posting (presumably) requires a title. So, it's best we handle all the jobs being scraped within this try-except block.
        except:
            all_jobs_scraped = True
            break
            # zakisalahuddin: Originally, you had "pass", but what if we choose to scrape more than the maximum number of jobs currently posted?
            pass 
        
        try:
            # Locations
            locations = WebDriverWait(div, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "mt-1.flex.items-center.space-x-1.rounded.text-xs.px-1.font-medium.border.bg-gray-50.w-fit.text-gray-700"))
            ).find_element(By.TAG_NAME, "span").text
        except:
            pass
        
        try:
            # Job Type
            jobTypeDiv = WebDriverWait(div, 10).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, ".flex.flex-wrap.gap-1\\.5"))
            ).find_elements(By.TAG_NAME, "span")
            jobTypes = ", ".join([span.text for span in jobTypeDiv if "$" not in span.text])  # Skipping Compensation
        except:
            pass
        
        try:
            # Company Name
            companyName = WebDriverWait(div, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "flex.flex-col.w-fit.mr-12"))
            ).find_element(By.TAG_NAME, "div").find_element(By.TAG_NAME, "span").text
        except:
            pass
        
        try:
            # About Company
            aboutCompanySpan = WebDriverWait(div, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "line-clamp-3.font-light"))
            )
            aboutCompany = driver.execute_script("""
                let element = arguments[0];
                let childNodes = Array.from(element.childNodes);
                let directText = '';
                childNodes.forEach(node => {
                    if (node.nodeType === Node.TEXT_NODE) {
                        directText += node.textContent;
                    }
                });
                return directText.trim();
            """, aboutCompanySpan)
        except:
            pass
        
        try:
            # Requirements
            requirementsSpan = WebDriverWait(div, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "flex.flex-col.mt-4.mb-2.space-y-2.text-sm.w-full"))
            ).find_elements(By.CLASS_NAME, "flex.space-x-1.w-full")[-1].find_elements(By.TAG_NAME, "span")[1]
            requirements = driver.execute_script("""
                let element = arguments[0];
                let childNodes = Array.from(element.childNodes);
                let directText = '';
                childNodes.forEach(node => {
                    if (node.nodeType === Node.TEXT_NODE) {
                        directText += node.textContent;
                    }
                });
                return directText.trim();
            """, requirementsSpan)
        except:
            pass
        
        try:
            # Compensation
            for span in jobTypeDiv:
                if "$" in span.text:
                    compensation = span.text
                    break
        except:
            pass
        
        try:
            # Tech
            techSpan = WebDriverWait(div, 10).until(
                EC.presence_of_element_located((By.CLASS_NAME, "flex.flex-col.mt-4.mb-2.space-y-2.text-sm.w-full"))
            ).find_elements(By.TAG_NAME, "div")[-1].find_elements(By.TAG_NAME, "span")[1]
            tech = driver.execute_script("""
                let element = arguments[0];
                let childNodes = Array.from(element.childNodes);
                let directText = '';
                childNodes.forEach(node => {
                    if (node.nodeType === Node.TEXT_NODE) {
                        directText += node.textContent;
                    }
                });
                return directText.trim();
            """, techSpan)
            if tech == requirements:
                tech = "N/A"
        except:
            pass
        
        # Append the data to the job_data list
        # zakisalahuddin: Added the "applicationLink" to the job data
        job_data.append({
            "Application Link": applicationLink,
            "Title": title,
            "Location": locations,
            "Job Type": jobTypes,
            "Company Name": companyName,
            "About Company": aboutCompany,
            "Requirements": requirements,
            "Compensation": compensation,
            "Tech": tech
        })
        
        # zakisalahuddin: Added the "applicationLink" to be printed for testing.
        print(applicationLink)
        print(title)
        print(locations)
        print(jobTypes)
        print(companyName)
        print(aboutCompany)
        print(requirements)
        print(compensation)
        print(tech)
        
        print("-------------------------------------")

        # zakisalahuddin: Moved this line of code here, to add entries in one-by-one
        # Create a DataFrame from the job data
        df = pd.DataFrame(job_data)

        # Save the DataFrame to an Excel file
        df.to_excel(file_path, index=False)

        # zakisalahuddin: Increment the "jobs_scraped" count by 1, and check if the number of "jobs_scraped" meets or exceeds the jobs we want to scrape, in order to break out of the while loop.
        jobs_scraped += 1

        # zakisalahuddin: Modified the message a bit, to make it clear how many jobs we have scraped
        print(f"Data written to {file_path} ({jobs_scraped} jobs entered)")
        logging.info(f"Data written to {file_path} ({jobs_scraped} jobs entered)")

        if jobs_scraped >= JOBS_TO_SCRAPE:
            sufficient_jobs_scraped = True
            break

    # zakisalahuddin: Untested, but I'm hoping it fixes the script pausing after an absurd number of jobs being scraped           
    if all_jobs_scraped:
        break
    
    # Check if reaching the end of the page
    scroll_height = driver.execute_script("return document.body.scrollHeight;")
    if screen_height * i > scroll_height:
        # break
        j += 1

# Close the WebDriver session
driver.quit()

# zakisalahuddin: Commenting out some lines of code, in order to implement writing to the Excel file for every job scraped, rather than all at once.
# Create a DataFrame from the job data
# df = pd.DataFrame(job_data)

# Get current date and time for directory name
# now = datetime.datetime.now()
# directory_name = f"JobData"
# file_path = os.path.join(directory_name, f"JobData_{now.strftime('%Y-%m-%d_%H-%M')}.xlsx")

# Create directory if it does not exist
# os.makedirs(directory_name, exist_ok=True)

# Save the DataFrame to an Excel file
# df.to_excel(file_path, index=False)

# print(f"Data written to {file_path}")
# logging.info(f"Data written to {file_path}")

# zakisalahuddin: Added a message and log saying sufficient jobs were scraped, if applicable
print(f"Completed data entry to {file_path} ({jobs_scraped} jobs entered)")
logging.info(f"Completed data entry to {file_path} ({jobs_scraped} jobs entered)")
