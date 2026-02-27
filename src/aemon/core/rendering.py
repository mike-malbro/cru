"""
Rendering management for AEMON.
"""

import bpy
from typing import Dict, Any, Optional
from pathlib import Path

from ..utils.logging import setup_logger
from aemon.utilities.main_utilities.output_manager import (
    OutputDirectoryManager,
    OutputRunContext,
)


class RenderManager:
    """
    Manages video rendering in Blender.
    """
    
    def __init__(self, config: Dict[str, Any], account_id: str = None):
        """
        Initialize the Render Manager.
        
        Args:
            config: Configuration dictionary
            account_id: Account identifier for account-specific output directory
        """
        self.account_id = account_id
        self.logger = setup_logger(__name__)
        self.config = config
        
        # Set up account-specific output directory
        if account_id:
            from aemon.core.account_manager import AccountManager
            account_manager = AccountManager()
            account_paths = account_manager.get_account_paths(account_id)
            self.output_dir = account_paths['output_dir']
        else:
            # Legacy mode - use default output directory
            self.output_dir = Path(config.get("output_dir", "outputs"))
        
        self.output_dir.mkdir(parents=True, exist_ok=True)
        self._output_manager = OutputDirectoryManager(self.output_dir, account_id=account_id)
        self._current_run: Optional[OutputRunContext] = None
    
    def render(self, animation_data: Dict[str, Any]) -> str:
        """
        Render the animation to video.
        
        Args:
            animation_data: Animation configuration data
            
        Returns:
            Path to the rendered video file
        """
        finalized = False
        try:
            self.logger.info("🎬 Starting video rendering")
            run_context = self._output_manager.prepare_run()
            self._current_run = run_context
            output_dir = run_context.latest_dir
            
            # Import render utilities
            from ..utilities.render_utilities.render import render_output
            render_output(str(output_dir))
            
            # Get the rendered file path
            video_path = self._get_rendered_video_path(output_dir)
            
            if video_path and video_path.exists():
                self.logger.info(f"✅ Video rendered successfully: {video_path}")
                self._output_manager.finalize_run(
                    run_context,
                    status="rendered",
                    extra_metadata={"video_path": str(video_path)},
                )
                finalized = True
                return str(video_path)

            self._output_manager.finalize_run(run_context, status="failed")
            finalized = True
            raise FileNotFoundError("Rendered video file not found")
                
        except Exception as e:
            if not finalized and self._current_run is not None:
                self._output_manager.finalize_run(self._current_run, status="failed")
            self.logger.error(f"Failed to render video: {e}", exc_info=True)
            raise
    
    def _get_rendered_video_path(self, output_dir: Path) -> Optional[Path]:
        """Get the path to the rendered video file."""
        # Check for the rendered video file
        possible_paths = [
            output_dir / "render_output.mp4",
            output_dir / "animation_with_audio.mp4",
            Path("render_output.mp4"),  # Fallback to root directory
            Path("animation_with_audio.mp4")  # Fallback to root directory
        ]
        
        for path in possible_paths:
            if path.exists():
                return path
        
        return None

    def get_last_run_context(self) -> Optional[OutputRunContext]:
        """Return context for the most recent render run."""

        return self._current_run

    def update_run_metadata(
        self,
        *,
        status: Optional[str] = None,
        extra_metadata: Optional[Dict[str, Any]] = None,
    ) -> None:
        """Update metadata for the current run."""

        if self._current_run is None:
            return

        metadata = extra_metadata or {}
        final_status = status or "success"
        self._output_manager.finalize_run(
            self._current_run,
            status=final_status,
            extra_metadata=metadata,
        )
