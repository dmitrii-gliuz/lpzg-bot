import locale
import re
from collections import defaultdict
from datetime import datetime, date
from typing import Optional

import requests
from bs4 import BeautifulSoup, Tag
from requests import HTTPError
from requests.exceptions import RequestException

from config_handlers import load_config
from date_handlers import get_start_date, get_final_date, move_start_date_in_config_week_forward
from logger import logger


try:
    locale.setlocale(locale.LC_ALL, 'de_DE.UTF-8')
except locale.Error:
    logger.warning("Could not set locale to de_DE.UTF-8")


def add_spaces(string: str) -> str:
    """
    Adds spaces between specific patterns in a given string. The function checks if the
    string contains certain patterns and inserts spaces between matched groups.

    :param string: The input string in which spaces need to be added based on predefined patterns.
    :return: A modified string with spaces inserted between specific patterns.
    :rtype: str
    """
    result = string
    pattern = r'([a-zA-ZÄÃ¤ÖÜäöüß-]+)(\d{2}\.)|(\d{1,2}:\d{2})(\d{2}\.\d{2}\.\d{4})'
    if re.search(pattern, string):
        result = re.sub(pattern, r'\1\3 \2\4', string)
    return result


def get_soup(url: str) -> Optional[BeautifulSoup]:
    """
    Fetches data from the given URL and returns BeautifulSoup object
    """
    try:
        logger.info(f"Fetching data from {url}")

        # Add timeout and headers
        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        }

        r = requests.get(url, timeout=(10, 30), headers=headers)
        r.raise_for_status()

        logger.info(f"Data from {url} is fetched")
        return BeautifulSoup(r.content, 'html.parser')
    except HTTPError as e:
        response = e.response

        if response is not None:
            status_code = response.status_code
            reason = response.reason
            server = response.headers.get('Server')
            content_type = response.headers.get('Content-Type')
            text = response.text[:200]
            error_message = f"HTTP {status_code} {reason} from {url}: server={server!r}. content-type={content_type!r}, length={len(text)}, body={text!r}"
            headers_keys = list(response.headers.keys())
            logger.debug(f"Headers: {headers_keys}")
        else:
            error_message = f"HTTP error occurred while fetching data from {url}."
        logger.error(error_message)

        return None
    except requests.exceptions.Timeout:
        logger.error(f"Timeout occurred while fetching data from {url}")
        return None
    except RequestException as e:
        logger.error(f"An error occurred while fetching data from {url}: {str(e)}")
        return None


def get_website_content(url: str) -> Tag | None:
    soup = get_soup(url)
    if not soup:
        logger.error(f"Error parsing content from {url}")
        return None
    logger.info("Finding entry-content")
    entry_content = soup.find('div', {"class": "entry-content"})
    if not entry_content:
        logger.error("No entry-content found")
        return None
    return entry_content


def get_planlos_events(start_date: date, final_date: date) -> dict:
    """
    Fetches events from Planlos Leipzig
    :param start_date:
    :param final_date:
    :return:
    """
    url = "https://www.planlos-leipzig.org/"
    website_name = "Planlos Leipzig"
    logger.info(f"[{website_name}] Getting events...")
    entry_content = get_website_content(url)
    if not entry_content:
        return {}

    logger.info(f"[{website_name}] Finding h3 tags with dates")
    date_headers = entry_content.find_all('h3')
    if not date_headers:
        logger.error(f"[{website_name}] No date_headers found")
        return {}

    events = defaultdict(list)
    logger.info(f"[{website_name}] Parsing each date")
    for date_header in date_headers:
        logger.info(f"[{website_name}] Parsing date date_header: {date_header.text}")
        current_date = datetime.strptime(date_header.text, "%a., %d. %B %Y").date()
        if current_date < start_date:
            logger.info(f"[{website_name}] Skipping {current_date} because it is before the start date")
            continue

        if current_date >= final_date:
            logger.info(f"[{website_name}] Breaking the loop because {current_date} is after the final date")
            break

        event_date = str(current_date)
        logger.info(f"[{website_name}][{current_date}] Fetching events")
        next_tr = date_header.find_next("tr")

        while next_tr and next_tr.find("h3") is None:
            event_row = next_tr
            next_tr = event_row.find_next("tr")
            event_cells = event_row.find_all("td")
            if len(event_cells) != 2:
                logger.error(f"[{website_name}][{current_date}] No event cells found")
                break

            time_cell = event_cells[0]
            event_cell = event_cells[1]
            if not event_cell.a:
                logger.error(f"[{website_name}][{current_date}] No event link found")
                continue

            place = event_cell.em.text if event_cell.em else ""
            name = event_cell.a.text.strip()
            if not name:
                logger.error(f"[{website_name}][{current_date}] No event name found")
                continue

            url = event_cell.a.get("href")

            if not isinstance(url, str) or not url:
                logger.error(f"[{website_name}][{current_date}][{name}] No url found")
                continue

            event = {
                "name": name,
                "place": place,
                "time": add_spaces(time_cell.text.strip()),
                "URL": url
            }

            logger.info(f"[{website_name}][{current_date}][{name}] Event is fetched")
            events[event_date].append(event)

    logger.info(f"[{website_name}] Events are fetched")
    return events


def get_sachsenpunk_events(start_date: date, final_date: date) -> dict:
    """
    Fetches events from Sachsenpunk
    :param start_date:
    :param final_date:
    :return:
    """
    url = "https://sachsenpunk.de/dates/"
    website_name = "Sachsenpunk"
    logger.info(f"[{website_name}] Getting events...")
    entry_content = get_website_content(url)
    if not entry_content:
        return {}

    logger.info(f"[{website_name}] Finding p tags")
    p_tags = entry_content.find_all('p')
    if not p_tags:
        logger.error(f"[{website_name}] No p tags for found")
        return {}

    events = defaultdict(list)
    year_now = datetime.now().year
    month_now = datetime.now().month
    previous_month = 0
    processing_year = year_now

    for p in p_tags:
        logger.info(f"[{website_name}] Parsing p tag")
        date_match = re.match(r"((\d{1,2})\.(\d{1,2})\.)", p.text)
        if not date_match:
            continue

        processing_day = int(date_match.group(2))
        processing_month = int(date_match.group(3))
        logger.info(f"[{website_name}] Checking if there is announcement for the new year")

        # Checking if there is an announcement for the new year
        if previous_month > 0 and processing_month < previous_month:
            logger.info(f"[{website_name}] Announcement for the new year is found")
            processing_year += 1
            processing_year +=1
        elif month_now == 12 and processing_month <= 3:
            logger.info(f"[{website_name}] Announcement for the new year is found")
            processing_year = year_now + 1
        previous_month = processing_month

        current_date = datetime(processing_year, processing_month, processing_day).date()
        logger.info(f"[{website_name}] Current date: {current_date}")
        if current_date < start_date:
            logger.info(f"[{website_name}] Skipping {current_date} because it is before the start date")
            continue

        if current_date >= final_date:
            logger.info(f"[{website_name}] Breaking the loop because {current_date} is after the final date")
            break

        events_date = str(current_date)
        next_p = p.find_next('p')
        if next_p is None:
            logger.error(f"[{website_name}] No p tags found after the date: {events_date}")
            break

        current_events = next_p.text.split("\n")
        for event in current_events:
            logger.info(f"[{website_name}] Event: {event} is fetched")
            if "Leipzig" in event:
                logger.info(f"[{website_name}] Checking if the event is in Leipzig")
                event_str = event.removeprefix("Leipzig – ")
                events[events_date].append(event_str)
                logger.info(f"[{website_name}][{current_date}][{event_str}] Event is added")

    logger.info(f"[{website_name}] Events are fetched")
    return events


def get_full_songkick_url(ending: str) -> str:
    """
    Returns full URL from the ending
    :param ending:
    :return:
    """
    return "https://www.songkick.com" + ending


def get_songkick_events(start_date: date, final_date: date) -> dict:
    """
    Fetches events from Songkick
    :param start_date:
    :param final_date:
    :return:
    """
    url = "https://www.songkick.com/metro-areas/28528-germany-leipzig"
    website_name = "Songkick"
    logger.info(f"[{website_name}] Getting events...")
    soup = get_soup(url)
    if not soup:
        logger.error(f"[{website_name}] Unable to parse page")
        return {}

    logger.info(f"[{website_name}] Finding event-listings-element")
    event_elements = soup.find_all('li', {"class": "event-listings-element"})
    if not event_elements:
        logger.error(f"[{website_name}] No event-listings-element found")
        return {}

    events = defaultdict(list)
    for event_element in event_elements:
        logger.info(f"[{website_name}] Parsing event element")
        # event = {}
        time_tag = event_element.find("time")
        if not time_tag:
            logger.error(f"[{website_name}] No time tag found")
            continue

        datetime_property = time_tag.get('datetime')
        if not isinstance(datetime_property, str) or not datetime_property:
            logger.error(f"[{website_name}] No datetime property found")
            continue

        if len(datetime_property) == 10:
            current_datetime = datetime.strptime(datetime_property, "%Y-%m-%d")
            time_str = None
        else:
            current_datetime = datetime.strptime(datetime_property, "%Y-%m-%dT%H:%M:%S%z")
            time_str = current_datetime.strftime("%H:%M")

        current_date = current_datetime.date()
        logger.info(f"[{website_name}] Current date: {current_date}")
        if current_date < start_date:
            logger.info(f"[{website_name}] Skipping {current_date} because it is before the start date")
            continue

        if current_date >= final_date:
            logger.info(f"[{website_name}] Breaking the loop because {current_date} is after the final date")
            break

        date_str = str(current_datetime.date())
        logger.info(f"[{website_name}][{current_date}] Finding div with artist and venue location")
        div_artist = event_element.find('div', {"class": "artists-venue-location-wrapper"})
        if not div_artist:
            logger.error(f"[{website_name}][{current_date}] No div with artist and venue location found")
            continue

        logger.info(f"[{website_name}][{current_date}] Finding event-link and venue-link")
        event_link = div_artist.find('a', {"class": "event-link"})
        if not event_link:
            logger.error(f"[{website_name}][{current_date}] No event-link found")
            continue

        event_href = event_link.get('href')
        if not isinstance(event_href, str) or not event_href:
            logger.error(f"[{website_name}][{current_date}] No event-link found")
            continue

        venue_link = div_artist.find('a', {"class": "venue-link"})
        if not venue_link:
            logger.error(f"[{website_name}][{current_date}] No venue-link found")
            continue

        venue_href = venue_link.get('href')
        if not isinstance(venue_href, str) or not venue_href:
            logger.error(f"[{website_name}][{current_date}] No venue-link found")
            continue

        logger.info(f"[{website_name}] Finding event name")
        div_artist_strong = div_artist.find('strong')
        if not div_artist_strong:
            logger.error(f"[{website_name}][{current_date}] No event name found")
            continue

        event_name = div_artist_strong.get_text(strip=True)
        if not event_name:
            logger.error(f"[{website_name}][{current_date}] No event name found")
            continue
        event_url = get_full_songkick_url(event_href)
        venue_url = get_full_songkick_url(venue_href)
        venue_name = venue_link.text
        event = {
            'time': time_str,
            'name': event_name,
            'URL': event_url,
            'venue_name': venue_name,
            'venue_URL': venue_url
        }
        logger.info(f"[{website_name}][{current_date}][{event_name}] Event is fetched")
        events[date_str].append(event)

    logger.info(f"[{website_name}] Events are fetched")
    return events


def get_all_events(move_start_date: bool = False) -> dict:
    logger.info("Getting all events...")
    logger.info("Loading config")
    config = load_config()
    start_date = get_start_date(config)
    final_date = get_final_date(config)

    events = {
        "planlos": get_planlos_events(start_date, final_date),
        "sachsenpunk": get_sachsenpunk_events(start_date, final_date),
        "songkick": get_songkick_events(start_date, final_date)
    }
    move_start_date_config_property = config["move_start_date_week_forward_after_parsing"]
    if move_start_date_config_property and move_start_date:
        logger.info("Moving start date in config week forward")
        move_start_date_in_config_week_forward()
    logger.info("All events are fetched")
    return events
