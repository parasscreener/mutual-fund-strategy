"""
Scheduler for Daily Mutual Fund Screening
==========================================
Manages automated execution at 9:30 AM IST daily

Author: Quantitative Investment Research
Status: Production Ready
"""

import logging
import json
from datetime import time
from pathlib import Path
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz
from daily_pipeline import DailyPipeline

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/scheduler.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class SchedulerManager:
    """Manages scheduled execution of mutual fund screening"""
    
    def __init__(self, config_path: str = 'strategy-config.json'):
        """Initialize scheduler"""
        self.config_path = config_path
        self.scheduler = None
        self.pipeline = None
        
        # Load configuration
        with open(config_path, 'r') as f:
            self.config = json.load(f)
        
        logger.info("SchedulerManager initialized")
    
    def setup_scheduler(self) -> BackgroundScheduler:
        """
        Configure APScheduler for daily execution
        
        Returns:
            Configured BackgroundScheduler instance
        """
        logger.info("Setting up scheduler...")
        
        # Create scheduler
        self.scheduler = BackgroundScheduler(
            timezone=pytz.timezone(self.config['schedule']['timezone'])
        )
        
        # Get schedule configuration
        schedule_config = self.config['schedule']
        send_time = schedule_config['send_time']  # "09:30"
        
        # Parse time
        hour, minute = map(int, send_time.split(':'))
        
        # Configure daily job
        trigger = CronTrigger(
            hour=hour,
            minute=minute,
            day_of_week='mon-fri',  # Weekdays only
            timezone=pytz.timezone(self.config['schedule']['timezone'])
        )
        
        self.scheduler.add_job(
            func=self._job_handler,
            trigger=trigger,
            id='daily_mf_screening',
            name='Daily Mutual Fund Screening',
            replace_existing=True,
            coalesce=True,
            max_instances=1
        )
        
        logger.info(f"Scheduler configured for {send_time} AM IST (weekdays)")
        
        return self.scheduler
    
    def _job_handler(self):
        """Execute the daily screening pipeline"""
        logger.info("=" * 70)
        logger.info("SCHEDULER TRIGGERED: Daily Mutual Fund Screening")
        logger.info("=" * 70)
        
        try:
            # Initialize pipeline
            self.pipeline = DailyPipeline(self.config_path)
            
            # Run pipeline
            self.pipeline.run()
            
            logger.info("=" * 70)
            logger.info("✓ SCHEDULED JOB COMPLETED SUCCESSFULLY")
            logger.info("=" * 70)
            
        except Exception as e:
            logger.error(f"✗ SCHEDULED JOB FAILED: {str(e)}", exc_info=True)
    
    def start(self):
        """Start the scheduler"""
        if self.scheduler is None:
            self.setup_scheduler()
        
        self.scheduler.start()
        logger.info("✓ Scheduler started. Listening for scheduled tasks...")
        
        # Keep scheduler running
        try:
            self.scheduler._thread.join()
        except KeyboardInterrupt:
            self.stop()
    
    def stop(self):
        """Stop the scheduler gracefully"""
        logger.info("Stopping scheduler...")
        if self.scheduler and self.scheduler.running:
            self.scheduler.shutdown(wait=True)
            logger.info("✓ Scheduler stopped")
    
    def run_now(self):
        """Run pipeline immediately (for testing)"""
        logger.info("Running pipeline immediately (test mode)...")
        self._job_handler()
    
    def list_jobs(self):
        """List all scheduled jobs"""
        if self.scheduler is None:
            print("Scheduler not initialized")
            return
        
        jobs = self.scheduler.get_jobs()
        print(f"\nScheduled Jobs ({len(jobs)} total):")
        for job in jobs:
            print(f"  - {job.name} ({job.id})")
            print(f"    Trigger: {job.trigger}")
            print(f"    Next run: {job.next_run_time}")
            print()


def main():
    """Main scheduler execution"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Scheduler for Intelligent Mutual Fund Investment Strategy'
    )
    parser.add_argument(
        '--mode',
        choices=['start', 'test', 'list'],
        default='start',
        help='Execution mode'
    )
    parser.add_argument(
        '--config',
        default='strategy-config.json',
        help='Path to configuration file'
    )
    
    args = parser.parse_args()
    
    # Verify config exists
    if not Path(args.config).exists():
        logger.error(f"Configuration file not found: {args.config}")
        return 1
    
    # Create scheduler manager
    manager = SchedulerManager(args.config)
    
    if args.mode == 'start':
        logger.info("Starting scheduler in background mode...")
        logger.info("Press Ctrl+C to stop")
        manager.setup_scheduler()
        manager.start()
    
    elif args.mode == 'test':
        logger.info("Running pipeline in test mode (immediate execution)...")
        manager.run_now()
    
    elif args.mode == 'list':
        manager.setup_scheduler()
        manager.list_jobs()
    
    return 0


if __name__ == '__main__':
    import sys
    sys.exit(main())
