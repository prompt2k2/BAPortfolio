from django import forms
from .models import Comment, Post
from home.spam import HoneypotMixin, contains_link

class CommentForm(HoneypotMixin, forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['name', 'email', 'comment']
        widgets = {
            'comment': forms.Textarea(attrs={
                'rows': 4,
                'class': 'form-control',
                'placeholder': 'Share your thoughts...'
            }),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        
        }

    def clean_name(self):
        name = self.cleaned_data['name']
        if contains_link(name):
            raise forms.ValidationError('Please enter just your name.')
        return name

    def clean_comment(self):
        comment = self.cleaned_data['comment']
        if contains_link(comment):
            raise forms.ValidationError('Links aren\'t allowed in comments. Please remove them and try again.')
        return comment
