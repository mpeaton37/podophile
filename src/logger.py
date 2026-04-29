import logging
import os
import yaml

def load_logging_config():
    config_path = os.environ.get("PODO_CONFIG", "config.yaml")
    if not os.path.exists(config_path):
        return {}
    with open(config_path, "r") as f:
        config = yaml.safe_load(f)
    return config.get("logging", {})

def setup_logger(name, log_level=None):
    logging_config = load_logging_config()
    if log_level:
        level = log_level
    else:
        level_name = logging_config.get(name, logging_config.get("default", "INFO"))
        level = getattr(logging, level_name.upper(), logging.INFO)
    
    logger = logging.getLogger(name)
    logger.setLevel(level)
   
    if not logger.handlers:
        ch = logging.StreamHandler()
        ch.setLevel(level)
        formatter = logging.Formatter('[%(asctime)s] %(name)s %(levelname)s: %(message)s', datefmt='%H:%M:%S')
        ch.setFormatter(formatter)
        logger.addHandler(ch)
    logger.propagate = False
    return logger
