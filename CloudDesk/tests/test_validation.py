import pytest
from jsonschema import ValidationError
from src.handlers import check

def test_valid():
    check({'title':'Network','description':'Offline','priority':'High'},['title','description','priority'])

def test_invalid_priority():
    with pytest.raises(ValidationError): check({'priority':'Urgent'},[])

def test_unknown_field():
    with pytest.raises(ValidationError): check({'admin':True},[])
