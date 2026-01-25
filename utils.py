"""Utility functions for the bot"""
import re
from typing import Optional
from urllib.parse import urlparse


def is_valid_url(url: str) -> bool:
    """
    Validate if string is a valid URL
    
    Args:
        url: URL string to validate
        
    Returns:
        bool: True if valid URL
    """
    try:
        # Add scheme if not present
        if not url.startswith(('http://', 'https://', 'ftp://')):
            url = 'https://' + url
        
        result = urlparse(url)
        # Check if we have netloc (domain) and scheme
        return all([result.scheme, result.netloc])
    except Exception:
        return False


def normalize_url(url: str) -> str:
    """
    Normalize URL by adding scheme if missing
    
    Args:
        url: URL to normalize
        
    Returns:
        str: Normalized URL
    """
    url = url.strip()
    
    # Remove trailing slashes
    url = url.rstrip('/')
    
    # Add https if no scheme
    if not url.startswith(('http://', 'https://', 'ftp://')):
        url = 'https://' + url
    
    return url


def extract_domain(url: str) -> Optional[str]:
    """
    Extract domain from URL
    
    Args:
        url: URL to extract domain from
        
    Returns:
        str: Domain name or None
    """
    try:
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        parsed = urlparse(url)
        return parsed.netloc
    except Exception:
        return None


def truncate_text(text: str, max_length: int = 100, suffix: str = '...') -> str:
    """
    Truncate text to maximum length
    
    Args:
        text: Text to truncate
        max_length: Maximum length
        suffix: Suffix to add if truncated
        
    Returns:
        str: Truncated text
    """
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix


def format_size(bytes_size: int) -> str:
    """
    Format bytes size to human readable format
    
    Args:
        bytes_size: Size in bytes
        
    Returns:
        str: Formatted size (e.g., "1.5 MB")
    """
    for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
        if bytes_size < 1024.0:
            return f"{bytes_size:.2f} {unit}"
        bytes_size /= 1024.0
    return f"{bytes_size:.2f} PB"


def escape_markdown(text: str) -> str:
    """
    Escape markdown special characters for Telegram
    
    Args:
        text: Text to escape
        
    Returns:
        str: Escaped text
    """
    special_chars = ['_', '*', '[', ']', '(', ')', '~', '`', '>', '#', '+', '-', '=', '|', '{', '}', '.', '!']
    for char in special_chars:
        text = text.replace(char, f'\\{char}')
    return text


def format_list(items: list, bullet: str = '•', max_items: int = 5) -> str:
    """
    Format list of items with bullets
    
    Args:
        items: List of items
        bullet: Bullet character
        max_items: Maximum items to show
        
    Returns:
        str: Formatted list
    """
    if not items:
        return 'None'
    
    display_items = items[:max_items]
    result = '\n'.join([f"{bullet} {item}" for item in display_items])
    
    if len(items) > max_items:
        result += f"\n{bullet} ... and {len(items) - max_items} more"
    
    return result


def get_status_emoji(status: str) -> str:
    """
    Get emoji for status
    
    Args:
        status: Status string
        
    Returns:
        str: Emoji
    """
    status_map = {
        'AVAILABLE': '🟢',
        'UNAVAILABLE': '🔴',
        'AUTH_REQUIRED': '🔐',
        'REGION_BLOCKED': '🌍',
        'IP_BLOCKED': '🚫',
        'TIMEOUT': '⏱️',
        'ERROR': '❌',
        'SECURE': '✅',
        'LEAKED': '⚠️',
        'OUTDATED': '⚠️',
        'NO_INFO': 'ℹ️'
    }
    return status_map.get(status.upper(), '❓')


def validate_user_input(text: str, input_type: str = 'url') -> tuple[bool, str]:
    """
    Validate user input
    
    Args:
        text: Input text
        input_type: Type of input ('url', 'email', etc.)
        
    Returns:
        tuple: (is_valid, error_message)
    """
    if not text or not text.strip():
        return False, "Input cannot be empty"
    
    text = text.strip()
    
    if input_type == 'url':
        if len(text) > 2048:
            return False, "URL too long (max 2048 characters)"
        
        if not is_valid_url(text):
            return False, "Invalid URL format"
        
        return True, ""
    
    return True, ""


def create_progress_bar(percentage: float, length: int = 10) -> str:
    """
    Create a text-based progress bar
    
    Args:
        percentage: Percentage (0-100)
        length: Length of bar
        
    Returns:
        str: Progress bar
    """
    filled = int(length * percentage / 100)
    bar = '█' * filled + '░' * (length - filled)
    return f"{bar} {percentage:.0f}%"


def sanitize_filename(filename: str) -> str:
    """
    Sanitize filename by removing invalid characters
    
    Args:
        filename: Filename to sanitize
        
    Returns:
        str: Sanitized filename
    """
    # Remove invalid characters
    filename = re.sub(r'[<>:"/\\|?*]', '_', filename)
    # Remove leading/trailing spaces and dots
    filename = filename.strip('. ')
    # Limit length
    if len(filename) > 255:
        filename = filename[:255]
    return filename


def setup_logging(log_level: str = 'INFO', log_file: Optional[str] = None):
    """
    Setup logging configuration
    
    Args:
        log_level: Logging level
        log_file: Optional log file path
    """
    import sys

    from loguru import logger
    
    # Remove default handler
    logger.remove()
    
    # Add console handler with colors
    logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
        level=log_level,
        colorize=True
    )
    
    # Add file handler if specified
    if log_file:
        logger.add(
            log_file,
            format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function} - {message}",
            level=log_level,
            rotation="10 MB",
            retention="7 days",
            compression="zip"
        )
    
    logger.info("Logging configured successfully")
