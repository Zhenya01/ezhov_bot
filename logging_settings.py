import logging
import os
import sys
import traceback

logging.basicConfig(
    level=logging.DEBUG,
    format='[%(asctime)s: %(levelname)s, %(threadName)s, %(filename)s, %(funcName)s] %(message)s',
    handlers=[
        logging.FileHandler(f'{os.path.abspath(os.path.dirname(__file__))}/ezhov_bot.log', encoding='utf8'),
        logging.StreamHandler(sys.stdout)
    ]
)


def logging_uncaught_exceptions(ex_type, ex_value, trace_back):
    if issubclass(ex_type, KeyboardInterrupt):
        sys.__excepthook__(ex_type, ex_value, trace_back)
        return
    logging.critical(''.join(traceback.format_tb(trace_back)))
    logging.critical('{0}: {1}'.format(ex_type, ex_value))


sys.excepthook = logging_uncaught_exceptions

logger = logging.getLogger(__name__)


class FilterRepeatingBot(logging.Filter):
    def filter(self, record: logging.LogRecord):

        msg = record.getMessage()

        noisy_suffixes = (
            "No new updates found.",
        )

        noisy_prefixes = (
            "Entering: get_updates",
            "Exiting: get_updates",
            "Entering: send_message",
            "Exiting: send_message",
        )

        if msg.startswith(noisy_prefixes):
            return False
        if msg.endswith(noisy_suffixes):
            return False
        if "getUpdates" in msg:
            return False

        return True


class FilterRepeatingApplication(logging.Filter):
    def filter(self, record: logging.LogRecord):
        return not (record.getMessage().endswith('Starting next run of updating the persistence.')
                    or record.getMessage().endswith('Finished updating persistence.'))


class FilterRepeatingClient(logging.Filter):
    def filter(self, record: logging.LogRecord):
        return not (record.getMessage().endswith('"HTTP/1.1 200 OK"')
                    or record.getMessage().endswith('"HTTP/1.1 200 OK"'))


logging.getLogger('telegram._bot').addFilter(FilterRepeatingBot())
logging.getLogger('telegram.ext._application').addFilter(FilterRepeatingApplication())
logging.getLogger('httpx._client').addFilter(FilterRepeatingClient())
logging.getLogger('mtprotosender').setLevel(logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)
logging.getLogger("httpcore").setLevel(logging.WARNING)
logging.getLogger("telegram").setLevel(logging.INFO)
logging.getLogger("httpcore._trace").setLevel(logging.WARNING)

