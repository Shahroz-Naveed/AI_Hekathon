from agents import Agent, OpenAIChatCompletionsModel, ModelSettings, Runner,function_tool
from openai import AsyncOpenAI
from db.db import get_db
import os
from dotenv import load_dotenv
load_dotenv()
       
from typing import Any

#model  import
from model.model import add_stuedent


# Database connection
client = get_db()
collection = client["students"]



@function_tool
def read_students():
    print("Fetching all students...")
    """Fetch all students from the database.
    Returns:
        dict: A dictionary containing the list of students and any error message.
    Args:
        None
    
        """
    try:
        students = collection.find({})
        students_list = []
        for stud in students:
            stud["_id"] = str(stud["_id"])  # Convert ObjectId to string
            students_list.append(stud)
        print("Students fetched:", students_list)    

        return {
            "Data": students_list,
            "Error": False,
            "Message": "All students data fetched successfully"
        }
    except Exception as e:
        return {
            "Data": [],
            "Error": True,
            "Message": str(e)
        }


#for one student
@function_tool
def Search_student_by_id(id: int):
        print("searching student by name...")
        """get a student by name from the database.
        Args:
            name (str): The name of the student to fetch.
        Returns:
            dict: A dictionary containing the student data or error if appear.
        """
        try:
            student = collection.find_one({"id": id})
            if student:
                student["_id"] = str(student["_id"])  
                return {
                    "Data": student,
                    "Error": False,
                    "Message": "Student data found successfully"
                }
            else:
                return {
                    "Data": {},
                    "Error": True,
                    "Message": "no Student found"
                }

        except Exception as e:
            return {
                "Data": {},
                "Error": True,
                "Message": str(e)
            }

#for adding new candidate
@function_tool
def add_new_student(id: int, name: str, age: int, email: str, department:str):
    print("Adding student...")
    """Add a new student to the database.
    Args:
        add (add_stuedent): An instance of the add_stuedent model containing student details.
        name: str - The name of the student.
        id: int - The numeric ID of the student.
        email: str - The email address of the student.
    Returns:
        dict: A dictionary containing the result of the insertion operation.
    """
    try:
        result = collection.insert_one({
            "name": name, 
            "age":age, 
            "email": email, 
            "department": department
            })
        print("New Student added:", result.inserted_id)
        return {
            "Data": {"id": str(result.inserted_id)},
            "Error": False,
            "Message": "New Student added successfully"
        }
    except Exception as e:
        return {
            "Data": {},
            "Error": True,
            "Message": str(e)
        }
    except Exception as e:
        return {
            "Data": {},
            "Error": True,
            "Message": str(e)
        }



#for delete student
@function_tool
def delete_stu(id: int):
    print("Deleting student...")
    """"    Delete a student by name.
        Args:
            name (str): The name of the student to delete.
        Returns:
            dict: A dictionary containing the result of the deletion operation.

    """
    try:
        result = collection.delete_one({"id": id})
        if result.deleted_count > 0:
            return {
                "Data": {"id": id},
                "Error": False,
                "Message": "Student deleted successfully"
            }
        else:
            return {
                "Data": {},
                "Error": True,
                "Message": "Student not found"
            }
    except Exception as e:
        return {
            "Data": {},
            "Error": True,
            "Message": str(e)
        }
    


#for update student 
@function_tool
def update_stu(id: int, field: str, new_value: Any):
    print("Updating student...")

    """
    Update a single field for a student identified by `id`.

    Args:
        id (int): The student's numeric id (not Mongo _id).
        field (str): The field/column to update (e.g., "name", "age", "grade", "department", "email").
        new_value (Any): The new value to set.

    Returns:
        dict: Result payload with success/error info.
    """

    try:
        # Reject dangerous/invalid fields
        if field in ["_id"]:
            return {
                "Data": {},
                "Error": True,
                "Message": "Updating '_id' is not allowed"
            }

        allowed_fields = {"id", "name", "age", "grade", "department", "email"}
        if field not in allowed_fields:
            return {
                "Data": {},
                "Error": True,
                "Message": f"Invalid field '{field}'. Allowed: {sorted(list(allowed_fields))}"
            }

        if field in {"age", "id"}:
            try:
                new_value = int(new_value)
            except (TypeError, ValueError):
                return {
                    "Data": {},
                    "Error": True,
                    "Message": f"Field '{field}' must be an integer"
                }

        update_doc = {"$set": {field: new_value}}

        result = collection.update_one({"id": id}, update_doc)

        if result.matched_count == 0:
            return {
                "Data": {},
                "Error": True,
                "Message": f"Student with id={id} not found"
            }

        updated = collection.find_one({"id": id})
        if updated:
            updated["_id"] = str(updated["_id"])

        return {
            "Data": {"before_id": id, "updated_field": field, "new_value": new_value, "student": updated},
            "Error": False,
            "Message": "Student updated successfully"
        }

    except Exception as e:
        return {
            "Data": {},
            "Error": True,
            "Message": str(e)
        }




#########################################################

@function_tool
def get_total_students():
    """Return the total number of students."""
    try:
        count = collection.count_documents({})
        return {"Data": {"total_students": count}, "Error": False, "Message": "Total students counted"}
    except Exception as e:
        return {"Data": {}, "Error": True, "Message": str(e)}

@function_tool
def get_students_by_department():
    """Return student counts grouped by department."""
    try:
        pipeline = [
            {"$group": {"_id": "$department", "count": {"$sum": 1}}}
        ]
        result = list(collection.aggregate(pipeline))
        data = {item["_id"]: item["count"] for item in result}
        return {"Data": data, "Error": False, "Message": "Students by department"}
    except Exception as e:
        return {"Data": {}, "Error": True, "Message": str(e)}

@function_tool
def get_recent_onboarded_students(limit: int = 5):
    """Return the most recently added students."""
    try:
        students = list(collection.find().sort("_id", -1).limit(limit))
        for stud in students:
            stud["_id"] = str(stud["_id"])
        return {"Data": students, "Error": False, "Message": "Recent onboarded students"}
    except Exception as e:
        return {"Data": [], "Error": True, "Message": str(e)}

@function_tool
def get_active_students_last_7_days():
    """Mock: Return students active in the last 7 days (based on a mock 'last_active' field)."""
    from datetime import datetime, timedelta
    try:
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        students = list(collection.find({"last_active": {"$gte": seven_days_ago}}))
        for stud in students:
            stud["_id"] = str(stud["_id"])
        return {"Data": students, "Error": False, "Message": "Active students in last 7 days"}
    except Exception as e:
        return {"Data": [], "Error": True, "Message": str(e)}

def get_total_students_plain():
    try:
        count = collection.count_documents({})
        return {"Data": {"total_students": count}, "Error": False, "Message": "Total students counted"}
    except Exception as e:
        return {"Data": {}, "Error": True, "Message": str(e)}

def get_students_by_department_plain():
    try:
        pipeline = [
            {"$group": {"_id": "$department", "count": {"$sum": 1}}}
        ]
        result = list(collection.aggregate(pipeline))
        data = {item["_id"]: item["count"] for item in result}
        return {"Data": data, "Error": False, "Message": "Students by department"}
    except Exception as e:
        return {"Data": {}, "Error": True, "Message": str(e)}

def get_recent_onboarded_students_plain(limit: int = 5):
    try:
        students = list(collection.find().sort("_id", -1).limit(limit))
        for stud in students:
            stud["_id"] = str(stud["_id"])
        return {"Data": students, "Error": False, "Message": "Recent onboarded students"}
    except Exception as e:
        return {"Data": [], "Error": True, "Message": str(e)}

def get_active_students_last_7_days_plain():
    from datetime import datetime, timedelta
    try:
        seven_days_ago = datetime.utcnow() - timedelta(days=7)
        students = list(collection.find({"last_active": {"$gte": seven_days_ago}}))
        for stud in students:
            stud["_id"] = str(stud["_id"])
        return {"Data": students, "Error": False, "Message": "Active students in last 7 days"}
    except Exception as e:
        return {"Data": [], "Error": True, "Message": str(e)}
