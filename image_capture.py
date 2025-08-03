########################################################################
#
# Copyright (c) 2022, STEREOLABS.
#
# All rights reserved.
#
# THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS
# "AS IS" AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT
# LIMITED TO, THE IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR
# A PARTICULAR PURPOSE ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT
# OWNER OR CONTRIBUTORS BE LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL
# SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT
# LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES; LOSS OF USE,
# DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON ANY
# THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
# (INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE
# OF THIS SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
#
########################################################################

import pyzed.sl as sl
import cv2  # Import OpenCV library for displaying and saving images
import numpy as np # Import numpy for array manipulation
import datetime # Import datetime to generate unique timestamps for filenames
import os # Import os module for path manipulation

def main():
    # --- 1. Initialize ZED Camera ---
    # Create a Camera object
    zed = sl.Camera()

    # Create a InitParameters object and set configuration parameters
    init_params = sl.InitParameters()
    # Use HD720 resolution for a good balance of detail and performance.
    init_params.camera_resolution = sl.RESOLUTION.HD720
    init_params.camera_fps = 30  # Set frames per second

    # Open the camera
    err = zed.open(init_params)
    if err != sl.ERROR_CODE.SUCCESS:
        # If the camera cannot be opened, print the error and exit
        print(f"Camera Open Error: {repr(err)}. Please ensure the ZED camera is connected and the SDK is properly installed. Exiting program.")
        exit()

    # --- 2. Prepare for Image Capture and Processing ---
    # Create a sl.Mat object to store the image data from the ZED
    image_zed = sl.Mat()
    # Create a RuntimeParameters object for grabbing frames
    runtime_parameters = sl.RuntimeParameters()

    print("\n--- Capturing Single Image from ZED Camera ---")

    # --- 3. Grab a Single Frame ---
    # Grab a new image from the camera. A RuntimeParameters object must be given.
    if zed.grab(runtime_parameters) == sl.ERROR_CODE.SUCCESS:
        # A new image is available if grab() returns SUCCESS
        # Retrieve the left camera's view into our sl.Mat object
        zed.retrieve_image(image_zed, sl.VIEW.LEFT)

        # --- 4. Convert ZED Image to OpenCV Format ---
        # Convert the sl.Mat (ZED SDK image format) to an OpenCV Mat (NumPy array).
        image_ocv = image_zed.get_data()

        # --- 5. Display the Image ---
        # Display the image using OpenCV's imshow function
        cv2.imshow("ZED Captured Image (Left Camera)", image_ocv)

        # --- 6. Print Frame Information ---
        # Get the timestamp of the captured image
        timestamp = zed.get_timestamp(sl.TIME_REFERENCE.CURRENT)
        print(f"Image Captured | Resolution: {image_ocv.shape[1]}x{image_ocv.shape[0]} | Timestamp: {timestamp.get_milliseconds()} ms")

        # --- 7. Save the Image Automatically to the current working directory ---
        # Generate a unique filename using the current date and time (including milliseconds)
        current_time_str = datetime.datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3] # YYYYMMDD_HHMMSS_milliseconds
        # Construct the filename directly, without any sub-directory
        filename = f"zed_left_image_{current_time_str}.png"

        # Save the image using OpenCV's imwrite function.
        # Since 'filename' doesn't contain a path, it will save in the CWD.
        cv2.imwrite(filename, image_ocv)
        # Get the absolute path for confirmation message
        print(f"--> Image saved: {os.path.abspath(filename)}")

        # --- 8. Keep window open briefly and wait for user input to close ---
        print("\nImage displayed. Press any key to close the window and exit.")
        cv2.waitKey(0) # Wait indefinitely for a key press
    else:
        print("Failed to grab a frame from the ZED camera. Please check camera status.")

    # --- 9. Cleanup ---
    # Close the ZED camera
    zed.close()
    # Destroy all OpenCV windows to clean up GUI resources
    cv2.destroyAllWindows()
    print("--- Program Finished ---")

if __name__ == "__main__":
    main()
