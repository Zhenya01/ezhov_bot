import asyncio

from telegram import Update
from telegram.ext import ContextTypes
from telegram.constants import ParseMode

import cfg
import channel_points_module
from chat_management_module import delete_message
from database import delete_in_chat_message

from logging_settings import logger


# async def forward_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     await channel_points_module.add_points_for_comment(update, context)
#     thread_id = update.message.message_thread_id
#     threads = cfg.config_data['CHATS']['FORUM_THREADS']
#     logger.debug(f'Thread_id - {thread_id}, Posts_thread_id - {threads["posts"]}')
#     if thread_id in [threads['posts'], threads['tiktoks'], threads['ezhov_news'],
#                      threads['frontend_vlog'], threads['zhizhov']]:
#         logger.debug('Forwarding post to comments(checking streamer)')
#         if update.effective_user.id in [cfg.STREAMER_USER_ID]:
#             if update.message.media_group_id:
#                 await handle_media_group_forwarding(update, context, update.message.chat_id, update.message.chat_id)
#                 await handle_media_group_forwarding(update, context, cfg.CHANNEL_ID, update.message.chat_id)
#             else:
#                 logger.debug('forwarding post to comments')
#                 await context.bot.forward_message(update.message.chat_id,
#                                                   update.message.chat_id,
#                                                   update.message.message_id)
#                 logger.debug('forwarding post to channel')
#                 await asyncio.sleep(3)
#                 await context.bot.forward_message(cfg.CHANNEL_ID,
#                                                         update.message.chat_id,
#                                                         update.message.message_id)
#                 await asyncio.sleep(3)


async def forward_post_from_channel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    bot_me = await context.bot.get_me()
    first_name = bot_me.first_name
    print('bot_me', bot_me, first_name)
    if update.channel_post.author_signature != first_name:
        print('Forwarding post from channel')
        if update.effective_message.media_group_id:
            await handle_media_group_forwarding(update, context, cfg.FORUM_ID, update.effective_chat.id)
        else:
            logger.debug('forwarding post to comments')
            forwarded_message = await context.bot.forward_message(cfg.FORUM_ID,
                                              update.effective_chat.id,
                                              update.effective_message.message_id)
            await context.bot.pin_chat_message(cfg.FORUM_ID, forwarded_message.message_id, disable_notification=True)
            await asyncio.sleep(3)


async def handle_media_group_forwarding(update: Update, context: ContextTypes.DEFAULT_TYPE,
                                        to_chat_id, from_chat_id, message_thread_id=None):
    media_group_id = update.effective_message.media_group_id
    if 'media_groups' not in context.bot_data:
        context.bot_data['media_groups'] = {}

    key = f"{media_group_id}_{to_chat_id}_{message_thread_id}"
    if key not in context.bot_data['media_groups']:
        context.bot_data['media_groups'][key] = []
        context.application.job_queue.run_once(
            callback=forward_media_group_job,
            when=2,
            data={
                'key': key,
                'to_chat_id': to_chat_id,
                'from_chat_id': from_chat_id,
                'message_thread_id': message_thread_id
            }
        )
    context.bot_data['media_groups'][key].append(update.effective_message.message_id)


async def forward_media_group_job(context: ContextTypes.DEFAULT_TYPE):
    job_data = context.job.data
    key = job_data['key']
    message_ids = context.bot_data['media_groups'].pop(key, [])

    if message_ids:
        forwarded_messages = await context.bot.forward_messages(
            chat_id=job_data['to_chat_id'],
            from_chat_id=job_data['from_chat_id'],
            message_ids=message_ids,
            message_thread_id=job_data['message_thread_id']
        )
        await context.bot.pin_chat_message(cfg.FORUM_ID, forwarded_messages[0].message_id, disable_notification=True)


async def comment_under_the_post(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message_id = update.effective_message.message_id
    media_group_id = update.effective_message.media_group_id

    if media_group_id:
        if 'comment_media_groups' not in context.bot_data:
            context.bot_data['comment_media_groups'] = set()

        if media_group_id not in context.bot_data['comment_media_groups']:
            context.bot_data['comment_media_groups'].add(media_group_id)
            context.application.job_queue.run_once(callback=reply_to_message,
                                                   when=20,
                                                   data={
                                                       'message_id': message_id,
                                                       'group_id': update.effective_chat.id,
                                                       'media_group_id': media_group_id})
    else:
        context.application.job_queue.run_once(callback=reply_to_message,
                                               when=20,
                                               data={
                                                   'message_id': message_id,
                                                   'group_id': update.effective_chat.id})


async def reply_to_message(context: ContextTypes.DEFAULT_TYPE):
    message_id = context.job.data['message_id']
    group_id = context.job.data['group_id']
    await context.bot.send_message(group_id,
                                   f'<a href = "https://t.me/zdarovezhov_cummunity">👉 Всё наше каммунити тут!👈</a>\n'
                                   f'Переходи в камунити если хочешь больше общения)',
                                   reply_to_message_id=message_id,
                                   parse_mode=ParseMode.HTML,
                                   disable_notification=True)
