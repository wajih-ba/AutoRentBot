from dataclasses import dataclass
from typing import List
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as ec
from selenium.webdriver.support.ui import WebDriverWait


LISTINGS_URL = "https://appbrewery.github.io/Zillow-Clone/"
FORM_URL = (
    "https://docs.google.com/forms/d/e/"
    "1FAIpQLScBBdAhZYMUJEenWFKGT1RyXJiC2wa6LYugWbcy7xztkHLqLg/viewform"
)

ADDRESS_INPUT_XPATH = (
    '//*[@id="mG61Hd"]/div[2]/div/div[2]/div[1]/div/div/div[2]/div/div[1]/div/div[1]/input'
)
PRICE_INPUT_XPATH = (
    '//*[@id="mG61Hd"]/div[2]/div/div[2]/div[2]/div/div/div[2]/div/div[1]/div/div[1]/input'
)
LINK_INPUT_XPATH = (
    '//*[@id="mG61Hd"]/div[2]/div/div[2]/div[3]/div/div/div[2]/div/div[1]/div/div[1]/input'
)
SUBMIT_BUTTON_XPATH = '//*[@id="mG61Hd"]/div[2]/div/div[3]/div[1]/div[1]/div'


@dataclass
class PropertyListing:
    address: str
    price: str
    link: str


class RentMessenger:
    def __init__(self) -> None:
        chrome_options = webdriver.ChromeOptions()
        chrome_options.add_experimental_option("detach", True)
        self.driver = webdriver.Chrome(options=chrome_options)

    @staticmethod
    def _normalize_price(raw_price: str) -> str:
        return raw_price.split("+")[0].split("/")[0].strip()

    def fetch_listings(self) -> List[PropertyListing]:
        response = requests.get(LISTINGS_URL, timeout=15)
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        listings: List[PropertyListing] = []
        seen_links = set()

        for card in soup.find_all("div", class_="StyledPropertyCardDataWrapper"):
            anchor = card.find("a")
            address_tag = card.find("address")
            price_tag = card.find("span", class_="PropertyCardWrapper__StyledPriceLine")

            if not anchor or not anchor.get("href") or not address_tag or not price_tag:
                continue

            full_link = urljoin("https://www.zillow.com", anchor.get("href"))
            if full_link in seen_links:
                continue

            seen_links.add(full_link)
            listings.append(
                PropertyListing(
                    address=address_tag.get_text(strip=True),
                    price=self._normalize_price(price_tag.get_text()),
                    link=full_link,
                )
            )

        return listings

    def send_form(self, listings: List[PropertyListing]) -> None:
        if not listings:
            print("No listings found to submit.")
            return

        wait = WebDriverWait(self.driver, 8)

        for listing in listings:
            self.driver.get(FORM_URL)

            address_input = wait.until(ec.element_to_be_clickable((By.XPATH, ADDRESS_INPUT_XPATH)))
            price_input = wait.until(ec.element_to_be_clickable((By.XPATH, PRICE_INPUT_XPATH)))
            link_input = wait.until(ec.element_to_be_clickable((By.XPATH, LINK_INPUT_XPATH)))

            address_input.clear()
            address_input.send_keys(listing.address)

            price_input.clear()
            price_input.send_keys(listing.price)

            link_input.clear()
            link_input.send_keys(listing.link)

            wait.until(ec.element_to_be_clickable((By.XPATH, SUBMIT_BUTTON_XPATH))).click()

    def close(self) -> None:
        self.driver.quit()


def main() -> None:
    bot = RentMessenger()
    try:
        listings = bot.fetch_listings()
        print(f"Found {len(listings)} listings.")
        bot.send_form(listings)
    finally:
        bot.close()
if __name__ == "__main__":
    main()