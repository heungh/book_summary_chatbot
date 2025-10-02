import streamlit as st
import boto3
import PyPDF2
import io
from datetime import datetime
import json


class BookSummaryChatbot:
    def __init__(self, region_name="us-east-1", profile_name=None):
        # Initialize AWS clients with region and profile
        session = boto3.Session(profile_name=profile_name)
        self.bedrock_client = session.client("bedrock-runtime", region_name=region_name)
        self.s3_client = session.client("s3", region_name=region_name)
        self.region_name = region_name
        self.profile_name = profile_name
        self.bucket_name = "hhs-book-summary-chatbot-bucket"  # Change to your bucket

        # Model configurations
        self.models = {
            "claude-4.0": {
                "id": "us.anthropic.claude-sonnet-4-20250514-v1:0",
                "max_tokens": 200000,
                "input_cost": 0.003,
                "output_cost": 0.015,
            },
            "claude-4.5": {
                "id": "us.anthropic.claude-sonnet-4-5-20250929-v1:0",
                "max_tokens": 200000,
                "input_cost": 0.0008,
                "output_cost": 0.004,
            },
        }

    def get_account_info(self):
        """Get current AWS account information"""
        try:
            sts_client = boto3.Session(profile_name=self.profile_name).client(
                "sts", region_name=self.region_name
            )
            response = sts_client.get_caller_identity()
            return {
                "account_id": response.get("Account", "Unknown"),
                "user_arn": response.get("Arn", "Unknown"),
            }
        except Exception as e:
            return {"account_id": "Error", "user_arn": str(e)}

    def extract_text_from_pdf(self, pdf_file):
        """Extract text from uploaded PDF file"""
        try:
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            text = ""
            for page in pdf_reader.pages:
                text += page.extract_text() + "\n"
            return text
        except Exception as e:
            st.error(f"PDF 텍스트 추출 오류: {str(e)}")
            return None

    def upload_to_s3(self, file_content, filename):
        """Upload file content to S3"""
        try:
            key = f"books/{datetime.now().strftime('%Y%m%d_%H%M%S')}_{filename}"
            self.s3_client.put_object(
                Bucket=self.bucket_name,
                Key=key,
                Body=file_content,
                ContentType="text/plain",
            )
            return key
        except Exception as e:
            st.error(f"S3 업로드 오류: {str(e)}")
            return None

    def count_tokens(self, text):
        """Estimate token count (rough approximation: 1 token ≈ 4 characters)"""
        return len(text) // 4

    def chunk_text(self, text, model_name, chunk_overlap=500):
        """Split text into chunks that fit within model token limits"""
        max_tokens = self.models[model_name]["max_tokens"]
        # Reserve tokens for prompt and response (use 70% of max for input text)
        max_chunk_tokens = int(max_tokens * 0.7)
        max_chunk_chars = max_chunk_tokens * 4  # Rough conversion

        if len(text) <= max_chunk_chars:
            return [text]

        chunks = []
        start = 0

        while start < len(text):
            end = start + max_chunk_chars

            if end >= len(text):
                chunks.append(text[start:])
                break

            # Find a good break point (sentence end)
            break_point = text.rfind(".", start, end)
            if break_point == -1 or break_point <= start:
                break_point = end
            else:
                break_point += 1

            chunks.append(text[start:break_point])
            start = break_point - chunk_overlap

        return chunks

    def calculate_cost(self, input_tokens, output_tokens, model_name):
        """Calculate cost based on token usage and model"""
        model_config = self.models[model_name]
        input_cost = (input_tokens / 1000) * model_config["input_cost"]
        output_cost = (output_tokens / 1000) * model_config["output_cost"]
        return input_cost + output_cost

    def summarize_book(self, text, summary_type="detailed", model_name="claude-4.0"):
        """Generate book summary using selected Claude model with text chunking"""
        try:
            model_config = self.models[model_name]
            chunks = self.chunk_text(text, model_name)

            all_summaries = []
            total_input_tokens = 0
            total_output_tokens = 0

            for i, chunk in enumerate(chunks):
                if summary_type == "brief":
                    prompt = f"다음 책의 {i+1}번째 부분을 3-5문장으로 간단히 요약해주세요:\n\n{chunk}"
                else:
                    prompt = (
                        f"다음 책의 {i+1}번째 부분을 상세히 요약해주세요:\n\n{chunk}"
                    )

                input_tokens = self.count_tokens(prompt)
                total_input_tokens += input_tokens

                response = self.bedrock_client.invoke_model(
                    modelId=model_config["id"],
                    body=json.dumps(
                        {
                            "anthropic_version": "bedrock-2023-05-31",
                            "max_tokens": 2000,
                            "messages": [{"role": "user", "content": prompt}],
                        }
                    ),
                )

                result = json.loads(response["body"].read())
                chunk_summary = result["content"][0]["text"]
                output_tokens = self.count_tokens(chunk_summary)
                total_output_tokens += output_tokens

                all_summaries.append(chunk_summary)

            # Combine all chunk summaries
            if len(all_summaries) > 1:
                combined_prompt = (
                    f"다음은 책의 각 부분별 요약들입니다. 이를 하나의 통합된 {'간단한' if summary_type == 'brief' else '상세한'} 요약으로 정리해주세요:\n\n"
                    + "\n\n".join(all_summaries)
                )

                final_input_tokens = self.count_tokens(combined_prompt)
                total_input_tokens += final_input_tokens

                response = self.bedrock_client.invoke_model(
                    modelId=model_config["id"],
                    body=json.dumps(
                        {
                            "anthropic_version": "bedrock-2023-05-31",
                            "max_tokens": 3000,
                            "messages": [{"role": "user", "content": combined_prompt}],
                        }
                    ),
                )

                result = json.loads(response["body"].read())
                final_summary = result["content"][0]["text"]
                final_output_tokens = self.count_tokens(final_summary)
                total_output_tokens += final_output_tokens
            else:
                final_summary = all_summaries[0]

            cost = self.calculate_cost(
                total_input_tokens, total_output_tokens, model_name
            )

            return {
                "summary": final_summary,
                "input_tokens": total_input_tokens,
                "output_tokens": total_output_tokens,
                "cost": cost,
                "chunks_processed": len(chunks),
            }

        except Exception as e:
            st.error(f"요약 생성 오류: {str(e)}")
            return None

    def chat_about_book(self, question, book_text, model_name="claude-4.0"):
        """Answer questions about the book content"""
        try:
            model_config = self.models[model_name]
            
            # Truncate book text if too long
            max_context_chars = 50000  # Limit context size
            if len(book_text) > max_context_chars:
                book_text = book_text[:max_context_chars] + "..."
            
            prompt = f"""다음은 책의 내용입니다:

{book_text}

위 책 내용을 바탕으로 다음 질문에 답해주세요:
질문: {question}

답변은 책의 내용에 근거하여 정확하고 자세하게 해주세요."""

            input_tokens = self.count_tokens(prompt)

            response = self.bedrock_client.invoke_model(
                modelId=model_config["id"],
                body=json.dumps(
                    {
                        "anthropic_version": "bedrock-2023-05-31",
                        "max_tokens": 2000,
                        "messages": [{"role": "user", "content": prompt}],
                    }
                ),
            )

            result = json.loads(response["body"].read())
            answer = result["content"][0]["text"]
            output_tokens = self.count_tokens(answer)
            cost = self.calculate_cost(input_tokens, output_tokens, model_name)

            return {
                "answer": answer,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "cost": cost,
            }

        except Exception as e:
            st.error(f"챗봇 응답 오류: {str(e)}")
            return None


def get_aws_profiles():
    """Get available AWS profiles from ~/.aws/credentials"""
    try:
        import configparser
        import os

        credentials_path = os.path.expanduser("~/.aws/credentials")
        if not os.path.exists(credentials_path):
            return ["default"]

        config = configparser.ConfigParser()
        config.read(credentials_path)
        profiles = list(config.sections())

        if "default" not in profiles:
            profiles.insert(0, "default")

        return profiles
    except Exception:
        return ["default"]


def main():
    st.set_page_config(page_title="Book Summary Chatbot", page_icon="📚", layout="wide")

    st.title("📚 Book Summary Chatbot")
    st.markdown("PDF 책을 업로드하고 AI가 요약해드립니다!")

    # Sidebar for AWS Account IDs and Region Selection
    with st.sidebar:
        st.header("🔧 AWS 설정")

        # Fixed region - North America only
        selected_regions = ["us-east-1"]
        st.info("리전: 북미 (버지니아)")

        st.markdown("---")

        # AWS Profile selection with account info
        available_profiles = get_aws_profiles()
        selected_profile = st.selectbox(
            "AWS 프로필",
            available_profiles,
            help="~/.aws/credentials 파일의 프로필 선택",
        )

        # Show account info for selected profile
        try:
            session = boto3.Session(
                profile_name=selected_profile if selected_profile != "default" else None
            )
            sts_client = session.client("sts", region_name="us-east-1")
            account_info = sts_client.get_caller_identity()
            st.info(f"계정 ID: {account_info.get('Account', 'Unknown')}")
        except Exception as e:
            st.error(f"계정 정보 조회 실패: {str(e)}")

        st.header("설정")

        # Model selection
        model_name = st.selectbox(
            "Claude 모델 선택",
            ["claude-4.0", "claude-4.5"],
            index=0,  # Default to claude-4.0
            help="Claude 4.0: 더 정확하지만 비쌈 | Claude 4.5: 빠르고 저렴",
        )

        summary_type = st.selectbox(
            "요약 타입",
            ["detailed", "brief"],
            format_func=lambda x: "상세 요약" if x == "detailed" else "간단 요약",
        )

        # Initialize a temporary chatbot instance for model info
        temp_chatbot = BookSummaryChatbot()
        selected_model = temp_chatbot.models[model_name]
        st.markdown("---")
        st.markdown("**선택된 모델 정보:**")
        st.markdown(f"- 입력: ${selected_model['input_cost']}/1K tokens")
        st.markdown(f"- 출력: ${selected_model['output_cost']}/1K tokens")
        st.markdown(f"- 최대 토큰: {selected_model['max_tokens']:,}")

        st.markdown("---")
        st.markdown("**사용법:**")
        st.markdown("1. Claude 모델 선택")
        st.markdown("2. PDF 파일 업로드")
        st.markdown("3. 요약 타입 선택")
        st.markdown("4. 요약 생성 버튼 클릭")

    # Main content area
    region_options = {
        "us-east-1": "북미 (버지니아)",
    }
    
    selected_regions = ["us-east-1"]

    # Display selected configuration
    st.info(
        f"🔐 프로필: {selected_profile} | 리전: 북미 (버지니아)"
    )

    # Process the single region
    region = "us-east-1"
    
    # Initialize chatbot for current region
    chatbot = BookSummaryChatbot(
        region_name=region,
        profile_name=selected_profile if selected_profile != "default" else None,
    )

    # Display account info for current region
    account_info = chatbot.get_account_info()
    st.write(f"현재 계정: {account_info['account_id']}")

    st.write("📤 파일 업로드")
    uploaded_file = st.file_uploader(
        "PDF 파일 선택",
        type=["pdf"],
        help="PDF 형식의 책 파일만 업로드 가능합니다",
    )

    if uploaded_file:
        st.success(f"파일 업로드됨: {uploaded_file.name}")

        if st.button("📝 요약 생성", type="primary"):
            with st.spinner("PDF 텍스트 추출 중..."):
                text = chatbot.extract_text_from_pdf(uploaded_file)

            if text:
                with st.spinner("S3에 업로드 중..."):
                    s3_key = chatbot.upload_to_s3(
                        text.encode("utf-8"), f"{uploaded_file.name}"
                    )

                if s3_key:
                    st.success(f"S3 업로드 완료: {s3_key}")

                    with st.spinner("AI 요약 생성 중..."):
                        result = chatbot.summarize_book(
                            text, summary_type, model_name
                        )

                    if result:
                        st.session_state["summary_result"] = result
                        st.session_state["book_title"] = uploaded_file.name
                        st.session_state["book_text"] = text  # Store book text for chatbot

    # Display summary results and chatbot in columns
    if "summary_result" in st.session_state:
        st.markdown("---")
        
        # Create two columns for summary and chatbot
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.subheader("📋 요약 결과")
            
            result = st.session_state["summary_result"]
            st.write(f"📖 {st.session_state['book_title']}")

            # Token and cost information
            col_a, col_b, col_c = st.columns(3)
            with col_a:
                st.metric("입력 토큰", f"{result['input_tokens']:,}")
            with col_b:
                st.metric("출력 토큰", f"{result['output_tokens']:,}")
            with col_c:
                st.metric("예상 비용", f"${result['cost']:.4f}")

            # Summary content with scrollable container
            st.markdown("### 📝 요약 내용")
            st.markdown(
                f"""
                <div style="
                    height: 400px; 
                    overflow-y: auto; 
                    padding: 15px; 
                    border: 1px solid #ddd; 
                    border-radius: 5px; 
                    background-color: #f9f9f9;
                    white-space: pre-wrap;
                ">
                {result["summary"]}
                </div>
                """,
                unsafe_allow_html=True
            )
        
        with col2:
            st.subheader("💬 책 내용 질문하기")
            
            # Initialize chat history
            if "chat_history" not in st.session_state:
                st.session_state.chat_history = []
            
            # Display chat history
            chat_container = st.container()
            with chat_container:
                for i, (question, answer) in enumerate(st.session_state.chat_history):
                    st.markdown(f"**Q{i+1}:** {question}")
                    st.markdown(f"**A{i+1}:** {answer}")
                    st.markdown("---")
            
            # Question input
            question = st.text_input("책에 대해 궁금한 것을 물어보세요:", key="question_input")
            
            if st.button("질문하기", type="secondary"):
                if question:
                    with st.spinner("답변 생성 중..."):
                        chat_result = chatbot.chat_about_book(
                            question, 
                            st.session_state["book_text"], 
                            model_name
                        )
                    
                    if chat_result:
                        st.session_state.chat_history.append((question, chat_result["answer"]))
                        st.rerun()
                else:
                    st.warning("질문을 입력해주세요.")
            
            # Clear chat button
            if st.button("채팅 기록 지우기"):
                st.session_state.chat_history = []
                st.rerun()
    else:
        st.info("PDF 파일을 업로드하고 요약 생성 버튼을 클릭하세요.")

    # Footer
    st.markdown("---")
    st.markdown(
        "💡 **참고**: 토큰 수는 근사치이며, 실제 AWS 청구 금액과 다를 수 있습니다."
    )


if __name__ == "__main__":
    main()
