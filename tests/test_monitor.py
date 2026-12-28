from pathlib import Path

from playwright.sync_api import sync_playwright
from playwright_stream_monitor import StreamMonitor

def test_stream_monitor_live():
    # Construct local file URL
    html_path = Path(__file__).with_name("stream_test.html").resolve()
    file_url = html_path.as_uri()
    
    print(f"Opening test page: {file_url}")
    
    with sync_playwright() as p:
        # Launch browser in headless mode
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.goto(file_url)
        
        # Initialize the monitor on our selector
        monitor = StreamMonitor(page, "#output")
        
        # Start browser-side observer
        monitor.start_monitoring()
        
        # Click the start button to trigger the stream
        page.click("#start-btn")
        print("Click triggered, waiting for stream to complete...")
        
        # Wait dynamically for the stream to complete
        final_text = monitor.wait_for_stream_complete(timeout_sec=10.0, stall_timeout_sec=2.5)
        print(f"\nFinal Streamed Text:\n'{final_text}'\n")
        
        # Stop monitoring and get metrics
        metrics = monitor.stop_monitoring()
        
        print("=== STREAM MONITOR METRICS ===")
        print(f"Total Stream Duration: {metrics['total_duration_ms']:.2f}ms")
        print(f"Time-to-First-Token (TTFT): {metrics['ttft_ms']:.2f}ms")
        print(f"Total Mutations Detected: {metrics['total_mutations']}")
        print(f"Is Stream Stalled: {metrics['stalled']}")
        
        # Clean assertions
        assert metrics["stalled"] is False, "Stream should not be stalled."
        assert metrics["ttft_ms"] is not None, "First token should be detected."
        assert metrics["ttft_ms"] < 1000, "TTFT should be under 1s for a local simulated stream."
        assert len(final_text) > 50, "Stream text should contain the full sentence."
        
        print("\n🎉 ALL LIVE TEST ASSERTIONS PASSED SUCCESSFULLY!")
        browser.close()


def test_stall_detection_and_completion_reset():
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        page.set_content('<div id="output"></div>')
        page.clock.install()
        monitor = StreamMonitor(page, "#output")
        monitor.start_monitoring()
        page.evaluate("document.querySelector('#output').textContent = 'ready'")
        assert monitor.wait_for_stream_complete(stall_timeout_sec=0.1) == "ready"
        page.clock.fast_forward(3000)
        assert monitor.stop_monitoring()["stalled"] is False

        monitor.start_monitoring()
        page.clock.fast_forward(3000)
        assert monitor.stop_monitoring()["stalled"] is True

        monitor.start_monitoring()
        page.evaluate("document.querySelector('#output').textContent = 'one'")
        assert monitor.wait_for_stream_complete(stall_timeout_sec=0.1) == "one"
        page.evaluate("document.querySelector('#output').textContent = 'two'")
        page.clock.fast_forward(3000)
        assert monitor.stop_monitoring()["stalled"] is True

        monitor.start_monitoring()
        page.evaluate("document.querySelector('#output').textContent = 'first'")
        page.clock.fast_forward(3000)
        page.evaluate("document.querySelector('#output').textContent = 'last'")
        assert monitor.wait_for_stream_complete(stall_timeout_sec=0.1) == "last"
        assert monitor.stop_monitoring()["stalled"] is True
        browser.close()


if __name__ == "__main__":
    test_stream_monitor_live()
