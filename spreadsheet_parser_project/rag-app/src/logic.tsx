import { useState, type SubmitEvent } from 'react';

export function FileUpload(){
  const [file, setFile] = useState<FileList | null>(null);
  const [status, setStatus] = useState<string>(""); //updater function
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function file_upload(e: SubmitEvent<HTMLFormElement>){
    e.preventDefault();
    if (!file){
      setStatus("Choose a file first.");
      return;
    }

    const formData = new FormData();
    for (const f of file) {
      const relativePath = f.webkitRelativePath || f.name;
      formData.append("files", f, relativePath);
  }

    setIsSubmitting(true);
    setStatus("Uploading...");

    try{
      const response = await fetch("http://127.0.0.1:8000/upload",
        {
          method: "POST",
          body: formData
        }
      );
      if (!response.ok){
        const errText = await response.text();
        setStatus("Failed");
        throw new Error(errText || `Upload failed (${response.status})`);
      }
      setStatus("Upload complete")
    }
    catch(err){
      setStatus(`ERROR: FILE COULD NOT BE UPLOADED. ${err}`);
    }
    finally{
      setIsSubmitting(false);
    }
  }
  return(
      <main>
        <section id="spacer">
          <div className="inside-box">
            <form onSubmit={file_upload}>
              <label htmlFor="file-upload">Upload your file: </label>
              <input type="file" id="file-upload" name="files" webkitdirectory="" 
              onChange={e => setFile(e.target.files)}/>
              <button type="submit">Parse</button>
            </form>
            Status: {status}
          </div>
        </section>
      </main>
    );
}

export function Retrieval(){
  const [prompt, changePrompt] = useState<String>("");
  const [response, changeResponse] = useState<String>("");

  async function responseGeneration(SubmitEvent: SubmitEvent<HTMLFormElement>){
    SubmitEvent.preventDefault();
    const formData = new FormData(SubmitEvent.currentTarget);
    const text = (formData.get('promptInput') as string) || '';
    try{
      const input = await fetch("http://127.0.0.1:8000/retrieve",
        {method : "POST",
        headers: {
          "Content-Type": "application/json"
          },
        body: JSON.stringify({
          user_question: text
        })
        }
      )
      if (!input.ok) {
        throw new Error(`Retrieve failed (${input.status})`);
      }
      const data = await input.json();
      changeResponse(data.data ?? "Response failed, try again.")
    }
    
    catch{
      changeResponse("Could not answer correctly, please retry.")
    }
    finally{
      changePrompt(text)
    }
  }

  return(
      <main>
        <section id="spacer">
          <div className="inside-box">
            <form onSubmit={responseGeneration}>
              <input name="promptInput" placeholder='Enter your prompt' type='text' id='input'/>
                <div id="prompt">
                    {prompt}
                </div>
                <div id="response">
                  <p>
                    {response}
                  </p>
                </div>
            </form>
          </div>
        </section>
      </main>
  )
}