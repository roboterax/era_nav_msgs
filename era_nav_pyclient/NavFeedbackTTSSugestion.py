#!/usr/bin/env python3
import sys
import time
from era_nav_msgs.action import Navigate

class NavFeedbackTTSSuggestion:

  def __init__(self):
    self.fb_buf = []  # (time, Navigate.Feedback)
    self.history_tts = []  # (time, tts)

    self.obstacle_around_times = []

  def feed(self, fb):
    fb_time = time.time()
    self._push_to_buf(fb_time, fb)
    
    suggestion = self._tts_suggestion()
    if suggestion:
      self._push_to_tts_history(fb_time, suggestion)
    return suggestion

  def _tts_suggestion(self):
    if not self.fb_buf:
      return None

    latest_fb_time, latest_fb = self.fb_buf[-1]

    if latest_fb.code != 100:
      return None

    fb_msg = latest_fb.message
    if "RobotFarFromPath" in fb_msg:
      # return "机器人距离路径太远"
      return None  # 暂不播报此提示
    

    if "ClearObstacleAndRetry" in fb_msg:
      self._push_obstacle_around_time(latest_fb_time)

      if len(self.obstacle_around_times) >= 3:
        dt = latest_fb_time - self.obstacle_around_times[-3]
        # 最近 5 秒内触发过 3 次 ClearObstacleAndRetry, 则播报语音提示
        if dt < 5.0:
          if "ROBOT_IN_OBSTACLE" in fb_msg or \
             "FATAL_COLLISION" in fb_msg or \
             "STUCK_WHILE_ESCAPING" in fb_msg:
            print("机器人移动过程中，周围出现障碍甚至碰撞，暂时无法继续移动")

          if "ASTAR_FAILED_FOR_TOO_LONG" in fb_msg or \
             "NO_ASTAR_PATH" in fb_msg:
            print("机器人路线被阻挡，暂时无路可走")

          # TODO: 改由外部控制 tts 播报频率，这里不再做检查？
          last_tts_time = self.history_tts[-1][0] if self.history_tts else 0.0
          if latest_fb_time - last_tts_time < 10.0:
            print("最近 10 秒内播报过 tts ，暂不播报")
            return None  # 最近 10 秒内播报过 tts ，不要播报太频繁

          # 先统一播报 "导航中 请注意避让"
          return "导航中 请注意避让"
  
    return None

  def _push_to_buf(self, fb_time, fb, max_age=5.0):
    self.fb_buf.append((fb_time, fb))
    self.fb_buf = [(t, f) for t, f in self.fb_buf if fb_time - t < max_age]

  def _push_to_tts_history(self, tts_time, tts, max_len=10):
    self.history_tts.append((tts_time, tts))
    if len(self.history_tts) > max_len:
      self.history_tts = self.history_tts[-max_len:]

  def _push_obstacle_around_time(self, obstacle_around_time, max_len=10):
    self.obstacle_around_times.append(obstacle_around_time)
    if len(self.obstacle_around_times) > max_len:
      self.obstacle_around_times = self.obstacle_around_times[-max_len:]

