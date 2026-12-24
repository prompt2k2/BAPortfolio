from django import forms
from .models import Comment, Post
from home.spam import COMMENT_MAX_CHARS, HoneypotMixin, contains_link, low_quality_reason

class CommentForm(HoneypotMixin, forms.ModelForm):
    class Meta:
        model = Comment
        fields = ['name', 'email', 'comment']
        widgets = {
            'comment': forms.Textarea(attrs={
                'rows': 4,
                'class': 'form-control',
                'placeholder': 'Share your thoughts...',
                'maxlength': COMMENT_MAX_CHARS,
            }),
            'name': forms.TextInput(attrs={'class': 'form-control'}),
            'email': forms.EmailInput(attrs={'class': 'form-control'}),
        
        }

    def clean_name(self):
        name = self.cleaned_data['name']
        if contains_link(name):
            raise forms.ValidationError('Please enter just your name.')
        if len(name.strip()) < 2:
            raise forms.ValidationError('Please enter your name.')
        return name.strip()

    def clean_comment(self):
        comment = self.cleaned_data['comment']
        if contains_link(comment):
            raise forms.ValidationError('Links aren\'t allowed in comments. Please remove them and try again.')
        reason = low_quality_reason(comment)
        if reason:
            raise forms.ValidationError(reason)
        return comment.strip()
