import gradio as gr
from PIL import Image
import numpy as np
import os
import boto3
import cv2
import json
from datetime import datetime
import time
from gradio_calendar import Calendar
from utils import (get_user_data_from_date, 
                   get_user_data_from_username, 
                   get_user_data_from_both)


# Initialize AWS Rekognition client
session = boto3.Session(region_name='ap-south-1')
rekognition = session.client('rekognition')

# Initialize collection and attendance sheet path
collection_id = 'opencvunivDB'
sample = {
    "person1": {
        "time": [],
        "name": "person one"
    }
}
attendence_sheet_path = "attendance/attendance.json"

# CSS for customizing Gradio app
css = """
h1 {
    text-align: center;
    display:block;
}
"""

# Function to register user face to AWS Rekognition collection
def register_user_face(face_data, user_name):
    # Check if face data or username is empty and return warnings
    if face_data is None:
        gr.Warning('Image not Captured!')
    if len(user_name) == 0:
        gr.Warning('Name not Present!')
        
    # Convert face data (PIL image) to numpy array and then to byte array
    img_np = np.array(face_data)
    _, buffer = cv2.imencode('.jpg', img_np)
    image_bytes = np.array(buffer).tobytes()
    
    # Initialize face_ids list to store face ID(s)
    face_ids = []
    
    # Detect face using Rekognition API
    det_res = detect_face(image_bytes)
    if len(det_res["FaceDetails"]) > 1:
        gr.Warning('Keep Only One Face in the Frame')
        return "Multiple face on the Cam!"
    
    # Measure the time for indexing the face in the Rekognition collection
    st1 = time.time()
    # Index face in the collection
    face = rekognition.index_faces(
            CollectionId=collection_id,
            Image={'Bytes': image_bytes},
            ExternalImageId=user_name,
            DetectionAttributes=['ALL']
        )
    print(f"Index time: {time.time() - st1}")
        
    # Add the face ID to the face_ids list
    face_ids.append([face["FaceRecords"][0]['Face']['FaceId']][0])

    # List all registered users in the collection
    st2 = time.time()
    user_list = rekognition.list_users(
            CollectionId=collection_id
        )
    print(f"List User time: {time.time() - st2}")

    # Extract the list of already registered usernames
    registered_user_name_list = []
    for user_idx in range(user_list["Users"].__len__()):
        registered_user_name = user_list["Users"][user_idx]['UserId']
        registered_user_name_list.append(registered_user_name)

    # If the user is already registered, associate the new face with the existing user
    if registered_user_name_list.count(user_name) > 0:
        st3 = time.time()
        rekognition.associate_faces(
                CollectionId=collection_id,
                UserId=user_name,
                FaceIds=face_ids
            )
        print(f"new face old user register time: {time.time() - st3}")
        
        gr.Info('Registered!')
        return "Added Face to Registered Id!"
    # If the user is not registered, create a new user and associate the face with the new user
    else:
        st4 = time.time()
        rekognition.create_user(
                    CollectionId=collection_id,
                    UserId=user_name
                )
        rekognition.associate_faces(
                CollectionId=collection_id,
                UserId=user_name,
                FaceIds=face_ids
            )
        print(f"new face register time: {time.time() - st4}")
        
        gr.Info('Registered!')
        return "Face Registered!"


# Function to detect faces using Rekognition API
def detect_face(img_byte):
    response = rekognition.detect_faces(Image={'Bytes': img_byte})
    return response


# Function to crop face from the image using bounding box
def crop_bbox(image, bbox):
    img = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
    img_copy = img.copy()

    # Calculate the bounding box coordinates
    image_height, image_width, _ = img.shape
    x = int(bbox['Left'] * image_width)
    y = int(bbox['Top'] * image_height)
    x2 = int((bbox['Left'] + bbox['Width']) * image_width)
    y2 = int((bbox['Top'] + bbox['Height']) * image_height)

    # Crop the image based on bounding box
    img_copy = img_copy[y:y2, x:x2]
    return img_copy, [x, y, x2, y2]

# Function to convert PIL image to byte array
def get_img_bytes(img_pil):
    img_np = np.array(img_pil)
    _, buffer = cv2.imencode('.jpg', img_np)
    image_bytes = np.array(buffer).tobytes()
    return img_np, image_bytes

# Function to capture attendance based on face recognition
def get_attendence(im):
    # Check if the image is not captured
    if im is None:
        gr.Warning('Image not Captured!')

    # Convert the captured image to byte array and detect faces
    img_np, image_bytes = get_img_bytes(im)
    det_res = detect_face(image_bytes)

    # Process each detected face
    for itr in range(len(det_res["FaceDetails"])):
        croped_img, _ = crop_bbox(img_np, det_res["FaceDetails"][itr]["BoundingBox"])
        _, buffer = cv2.imencode('.jpg', croped_img)
        image_bytes = np.array(buffer).tobytes()
        
        # Search the collection for user matches using the face
        search_response = rekognition.search_users_by_image(
                                        CollectionId=collection_id,
                                        Image={'Bytes': image_bytes},
                                        UserMatchThreshold=90
                                    ) 
        
        print("\nsearch result:")
        print(search_response)
        print("\n")
        
        # If a user match is found, retrieve the username and similarity score
        if len(search_response['UserMatches']) > 0:
            match = search_response['UserMatches'][0]
            pred_user_name = match['User']['UserId']
            face_similarity_score = round(float(match['Similarity']), 2)
    
    # Update attendance log with the recognized user
    now = datetime.now()
    todate = now.strftime("%d-%m-%Y")
    
    # Load the existing attendance data
    with open(attendence_sheet_path, "r") as json_file:
        attendence = json.load(json_file)
    
    # Check if today's date already exists in the attendance log
    date_check = lambda a, b: True if a == b else False
    is_today = [True for date in attendence.keys() if date_check(date, todate)]

    user_name = pred_user_name

    # If today's date exists, update attendance for the recognized user
    if is_today.__len__():
        is_person_added = [True for person in attendence[todate].keys() if date_check(person, user_name)]
        if is_person_added.__len__():
            attendence[todate][user_name]["time"].append(now.strftime("%H:%M:%S"))
        else:
            attendence[todate].update(sample)
            attendence[todate]["person1"]["time"].append(now.strftime("%H:%M:%S"))
            attendence[todate][user_name] = attendence[todate]["person1"]
            attendence[todate][user_name]["name"] = user_name
            del attendence[todate]["person1"]
    else:
        # If today's date does not exist, create a new entry
        attendence[todate] = sample
        attendence[todate]["person1"] = sample["person1"]
        attendence[todate]["person1"]["time"].append(now.strftime("%H:%M:%S"))
        attendence[todate]["person1"]["name"] = user_name

        attendence[todate][user_name] = attendence[todate]["person1"]
        del attendence[todate]["person1"]

    # Save the updated attendance data
    with open(attendence_sheet_path, 'w') as fp:
        json.dump(attendence, fp)

    # Provide feedback to the user
    gr.Info('Identified and added to database')
    return "Identified as `{}` with {}% Accuracy".format(pred_user_name, face_similarity_score)


# Function to retrieve user details (attendance) based on name and date
def get_user_details(name, date):
    with open(attendence_sheet_path, "r") as json_file:
        attendence_sheet = json.load(json_file)

    # Handle case where name is not provided
    if len(name) == 0:
        gr.Info('Provide the employee name')
        return get_user_data_from_date(attendence_sheet, date)

    # Handle case where attendance data for the selected date is unavailable
    if list(attendence_sheet.keys()).count(date.strftime("%d-%m-%Y")) == 0:
        gr.Info('No data on this date')
        return None
    # Retrieve user data based on name and date if both are provided
    elif (list(attendence_sheet.keys()).count(date.strftime("%d-%m-%Y")) > 0) and (len(name) > 0):
        output1 = get_user_data_from_both(attendence_sheet, name, date)
        return output1
    # Retrieve user data for the selected date if no name is provided
    elif list(attendence_sheet.keys()).count(date.strftime("%d-%m-%Y")) > 0:
        return get_user_data_from_date(attendence_sheet, date)


# Function to extract face IDs associated with user IDs
def get_user_faceids(face_list_response):
    user_face_dict = {}

    for face in face_list_response['Faces']:
        user_id = face.get("UserId")  # Get user ID if it exists
        face_id = face["FaceId"]
        
        if user_id:  # Only proceed if user_id is not None
            user_face_dict.setdefault(user_id, []).append(face_id)

    return user_face_dict

    
# Function to deregister user or face from the collection
def deregister_face(user_name, face_id):
    # Get list of all registered users and faces in the collection
    user_list_response = rekognition.list_users(
            CollectionId=collection_id
        )["Users"]
    user_list = [item["UserId"] for item in user_list_response]
    face_list_response = rekognition.list_faces(CollectionId=collection_id)
    
    # Extract all face IDs from the face list
    face_ids = []
    for face in face_list_response['Faces']:
        face_ids.append(face['FaceId'])
    user_face_dict = get_user_faceids(face_list_response)

    # Handle deregistration if both username and face ID are provided
    if (len(user_name) > 0) and (len(face_id) > 0):
        
        if (user_list.count(user_name) > 0) and (len(user_face_dict[user_name]) > 0):
            diss_assoc_response = rekognition.disassociate_faces(
                CollectionId=collection_id,
                UserId=user_name,
                FaceIds=[face_id]
            )

            face_del_response = rekognition.delete_faces(CollectionId=collection_id,
                                    FaceIds=[face_id])
            
            message = "User Face Deleted!"
            gr.Info(message)
            return message
        else:
            message = "User name or FaceId doesn't exist!"
            gr.Info(message)
            return message

    # Handle deregistration if only username is provided (delete all associated faces)
    elif (len(user_name) > 0) and (len(face_id) == 0):
        if user_list.count(user_name) > 0:
            user_del_response = rekognition.delete_user(
                    CollectionId=collection_id,
                    UserId=user_name
                )

            face_del_response = rekognition.delete_faces(CollectionId=collection_id,
                                    FaceIds=user_face_dict[user_name])
            
            message = "User Deleted!"
            gr.Info(message)
            return message
        
        else:
            message = "User doesn't exist!"
            gr.Info(message)
            return message
        
    else:
        gr.Warning('please fill specific fields!')


if __name__ == "__main__":
    title = "Automated Attendance System"
    # Define the Gradio interface
    with gr.Blocks(title=title, css = css) as app:
    
        # Tab for registering a new face
        with gr.Tab(label="Registration"):
            m = gr.Markdown("# Face Registration")
            with gr.Row() as row:
                with gr.Column():
                    webcam = gr.Image(sources=["webcam"], streaming=False, type="pil")
                    label = gr.Textbox(label="Name", placeholder = "name_middlename_surname (Required)") 

                    with gr.Row():
                        register_btn = gr.Button("Register")
                        clear = gr.ClearButton([webcam, label])

            output = gr.Textbox(label="Output")
            # Call the registration function when the button is clicked
            register_btn.click(fn=register_user_face,
                    inputs=[webcam, label],
                    outputs=output)
            
        # Tab for deregistering a user or face
        with gr.Tab(label="De-registration"):
            m = gr.Markdown("# Face De-registration")
            with gr.Row() as row:
                with gr.Column():
                    employee_name = gr.Textbox(label="Name", placeholder = "name_middlename_surname") 
                face_id = gr.Textbox(label="FaceId") 

            with gr.Row():
                with gr.Column():
                    deregister_btn = gr.Button("De-register")
                with gr.Column():
                    clear = gr.ClearButton([employee_name, face_id])
            output = gr.Textbox(label="Output")
            # Call the deregistration function when the button is clicked
            deregister_btn.click(fn=deregister_face, 
                                 inputs=[employee_name, face_id],
                                 outputs=output)
        
        
        # Tab for capturing attendance
        with gr.Tab(label="Attendance"):
            m = gr.Markdown("# Daily Attendance")
            with gr.Row() as row:
                with gr.Column():
                    webcam = gr.Image(sources=["webcam"], streaming=False, type="pil")

                    with gr.Row():
                        identify_btn = gr.Button("Attendence")
                        clear = gr.ClearButton([webcam])

            output = gr.Textbox(label="Output")
            # Call the attendance function when the button is clicked
            identify_btn.click(fn=get_attendence,
                    inputs=[webcam],
                    outputs=output)
            

        # Tab for checking attendance
        with gr.Tab(label="Check Attendance"):
            m = gr.Markdown("# Attendance Check")

            with gr.Row():
                with gr.Column():
                    identity_name = gr.Textbox(label="Identity Name", placeholder = "name_middlename_surname",
                                               info="Provide Name of the Employee")
                
                with gr.Column():
                    # date = gr.Textbox(label="Date", placeholder= "dd-mm-yyyy")
                    date = Calendar(type="datetime", label="Select a date", info="Click the calendar icon to bring up the calendar.")
            
            with gr.Row():
                with gr.Column():
                    submit_btn = gr.Button("Submit")
                
            query_df = gr.Dataframe(label="Query Output")
                
            with gr.Row():
                with gr.Column():
                    clear = gr.ClearButton([identity_name, date, query_df])

            # Call the function to get user details when the button is clicked
            submit_btn.click(fn=get_user_details,
                    inputs=[identity_name, date],
                    outputs=query_df)
        
    # Launch the Gradio app
    app.launch(favicon_path="favicon_io/favicon.ico")
